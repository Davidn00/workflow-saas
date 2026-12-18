"""Application services for organization management."""

import re
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.modules.audit.service import AuditService
from app.modules.authorization.models import Role
from app.modules.identity.email_tokens import encrypt_email_token
from app.modules.identity.models import IdentityEmailOutbox, User
from app.modules.identity.security import generate_opaque_token, hash_token
from app.modules.organizations.models import (
    Membership,
    Organization,
    OrganizationInvitation,
)

settings = get_settings()


def generate_slug(name: str) -> str:
    """Generate a normalized organization slug."""

    normalized = name.lower().strip()
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized)
    normalized = normalized.strip("-")

    return f"{normalized[:80]}-{uuid.uuid4().hex[:8]}"


class OrganizationService:
    """Business logic for organizations and memberships."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_organization(
        self,
        user: User,
        name: str,
        owner_role_id: uuid.UUID,
    ) -> Organization:
        """Create a workspace and its initial owner membership."""

        organization = Organization(
            name=name.strip(),
            slug=generate_slug(name),
        )

        try:
            self.db.add(organization)
            self.db.flush()

            owner_membership = Membership(
                organization_id=organization.id,
                user_id=user.id,
                role_id=owner_role_id,
                status="ACTIVE",
            )

            self.db.add(owner_membership)
            self.db.commit()
            self.db.refresh(organization)

            return organization

        except Exception:
            self.db.rollback()
            raise

    def create_invitation(
        self,
        organization_id: uuid.UUID,
        invited_by_user_id: uuid.UUID,
        email: str,
        role_id: uuid.UUID,
    ) -> tuple[OrganizationInvitation, str]:
        """Create a secure invitation token."""

        normalized_email = email.strip().lower()

        existing_user = self.db.scalar(select(User).where(User.email == normalized_email))

        if existing_user is not None:
            existing_membership = self.db.scalar(
                select(Membership).where(
                    Membership.organization_id == organization_id,
                    Membership.user_id == existing_user.id,
                )
            )

            if existing_membership is not None:
                raise ApplicationError(
                    code="resource_conflict",
                    status_code=409,
                )

        raw_token = generate_opaque_token()

        # Encrypt the raw token for secure persistence.
        encrypted_token = encrypt_email_token(raw_token)

        invitation = OrganizationInvitation(
            organization_id=organization_id,
            email=normalized_email,
            role_id=role_id,
            token_hash=hash_token(raw_token),
            encrypted_token=encrypted_token,
            invited_by_user_id=invited_by_user_id,
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.organization_invitation_expire_days),
        )

        try:
            self.db.add(invitation)
            # Queue the invitation email in the same transaction.
            # The raw token is stored encrypted, never in plain text.
            self.db.add(
                IdentityEmailOutbox(
                    user_id=existing_user.id if existing_user is not None else None,
                    recipient=normalized_email,
                    purpose="organization_invitation",
                    encrypted_token=encrypted_token,
                    expires_at=invitation.expires_at,
                )
            )

            if existing_user is not None:
                # Registered users receive a pending membership.
                # It becomes active only after accepting the invitation.
                self.db.add(
                    Membership(
                        organization_id=organization_id,
                        user_id=existing_user.id,
                        role_id=role_id,
                        status="PENDING",
                    )
                )

            self.db.commit()
            self.db.refresh(invitation)

        except Exception:
            self.db.rollback()
            raise

        return invitation, raw_token

    def accept_invitation(
        self,
        user: User,
        raw_token: str,
    ) -> Membership:
        """Accept a valid invitation and create an active membership."""

        now = datetime.now(UTC)

        invitation = self.db.scalar(
            select(OrganizationInvitation)
            .where(
                OrganizationInvitation.token_hash == hash_token(raw_token),
                OrganizationInvitation.accepted_at.is_(None),
                OrganizationInvitation.revoked_at.is_(None),
                OrganizationInvitation.expires_at > now,
            )
            .with_for_update()
        )

        if invitation is None:
            raise ApplicationError(
                code="invalid_or_expired_invitation",
                status_code=400,
            )

        # An invitation cannot be transferred to another email.
        if invitation.email != user.email.lower():
            raise ApplicationError(
                code="permission_denied",
                status_code=403,
            )

        existing = self.db.scalar(
            select(Membership)
            .where(
                Membership.organization_id == invitation.organization_id,
                Membership.user_id == user.id,
            )
            .with_for_update()
        )

        if existing is not None:
            if existing.status != "PENDING":
                raise ApplicationError(
                    code="resource_conflict",
                    status_code=409,
                )

            # Activate the existing pending membership.
            existing.status = "ACTIVE"
            existing.role_id = invitation.role_id
            membership = existing

        else:
            membership = Membership(
                organization_id=invitation.organization_id,
                user_id=user.id,
                role_id=invitation.role_id,
                status="ACTIVE",
            )
            self.db.add(membership)

        try:
            invitation.accepted_at = now
            self.db.commit()
            self.db.refresh(membership)

            return membership

        except Exception:
            self.db.rollback()
            raise

    def list_user_organizations(
        self,
        user_id: uuid.UUID,
    ) -> list[Organization]:
        """List only organizations with active memberships."""

        statement = (
            select(Organization)
            .join(Membership)
            .where(
                Membership.user_id == user_id,
                Membership.status == "ACTIVE",
                Organization.is_active.is_(True),
            )
            .order_by(Organization.name)
        )

        return list(self.db.scalars(statement).all())

    def update_membership_status(
        self,
        organization_id: uuid.UUID,
        membership_id: uuid.UUID,
        new_status: str,
        actor_user_id: uuid.UUID,
    ) -> Membership:
        """Activate or suspend an organization membership."""

        membership = self.db.scalar(
            select(Membership)
            .where(
                Membership.id == membership_id,
                Membership.organization_id == organization_id,
            )
            .with_for_update()
        )

        if membership is None:
            raise ApplicationError(
                code="resource_not_found",
                status_code=404,
            )

        owner_role = self.db.scalar(select(Role).where(Role.id == membership.role_id))

        # The organization owner cannot be suspended through this endpoint.
        if owner_role is not None and owner_role.code == "OWNER":
            raise ApplicationError(
                code="permission_denied",
                status_code=403,
            )

        # Keep the previous status for the audit trail.
        old_status = membership.status

        membership.status = new_status

        try:
            AuditService(
                self.db,
                organization_id,
            ).record(
                actor_user_id=actor_user_id,
                action="MEMBERSHIP_STATUS_CHANGED",
                resource_type="membership",
                resource_id=membership.id,
                metadata={
                    "old_status": old_status,
                    "new_status": new_status,
                },
            )

            self.db.commit()
            self.db.refresh(membership)
            return membership

        except Exception:
            self.db.rollback()
            raise

    def update_membership_role(
        self,
        organization_id: uuid.UUID,
        membership_id: uuid.UUID,
        new_role_id: uuid.UUID,
        actor_user_id: uuid.UUID,
    ) -> Membership:
        """Change a member's role within the same organization."""

        membership = self.db.scalar(
            select(Membership)
            .where(
                Membership.id == membership_id,
                Membership.organization_id == organization_id,
                Membership.status == "ACTIVE",
            )
            .with_for_update()
        )

        if membership is None:
            raise ApplicationError(
                code="resource_not_found",
                status_code=404,
            )

        current_role = self.db.get(Role, membership.role_id)
        new_role = self.db.get(Role, new_role_id)

        if current_role is None or new_role is None:
            raise ApplicationError(
                code="resource_not_found",
                status_code=404,
            )

        # Built-in roles are shared across organizations.
        if new_role.organization_id is not None or not new_role.is_system:
            raise ApplicationError(
                code="permission_denied",
                status_code=403,
            )

        # Ownership transfer requires a separate business operation.
        if current_role.code == "OWNER" or new_role.code == "OWNER":
            raise ApplicationError(
                code="permission_denied",
                status_code=403,
            )

        # Keep the previous role for the audit trail.
        old_role_id = membership.role_id
        old_role_code = current_role.code

        membership.role_id = new_role.id

        try:
            AuditService(
                self.db,
                organization_id,
            ).record(
                actor_user_id=actor_user_id,
                action="MEMBERSHIP_ROLE_CHANGED",
                resource_type="membership",
                resource_id=membership.id,
                metadata={
                    "old_role_id": str(old_role_id),
                    "old_role_code": old_role_code,
                    "new_role_id": str(new_role.id),
                    "new_role_code": new_role.code,
                },
            )

            self.db.commit()
            self.db.refresh(membership)
            return membership

        except Exception:
            self.db.rollback()
            raise
