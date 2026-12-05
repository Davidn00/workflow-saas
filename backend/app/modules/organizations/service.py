"""Application services for organization management."""

import re
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.modules.identity.models import User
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

        existing_membership = self.db.scalar(
            select(Membership)
            .join(
                User,
                User.id == Membership.user_id,
            )
            .where(
                Membership.organization_id == organization_id,
                User.email == normalized_email,
            )
        )

        if existing_membership is not None:
            raise ApplicationError(
                code="resource_conflict",
                status_code=409,
            )

        raw_token = generate_opaque_token()

        invitation = OrganizationInvitation(
            organization_id=organization_id,
            email=normalized_email,
            role_id=role_id,
            token_hash=hash_token(raw_token),
            invited_by_user_id=invited_by_user_id,
            expires_at=datetime.now(UTC)
            + timedelta(days=settings.organization_invitation_expire_days),
        )

        try:
            self.db.add(invitation)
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
            select(Membership).where(
                Membership.organization_id == invitation.organization_id,
                Membership.user_id == user.id,
            )
        )

        if existing is not None:
            raise ApplicationError(
                code="resource_conflict",
                status_code=409,
            )

        membership = Membership(
            organization_id=invitation.organization_id,
            user_id=user.id,
            role_id=invitation.role_id,
            status="ACTIVE",
        )

        try:
            invitation.accepted_at = now
            self.db.add(membership)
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
