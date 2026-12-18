"""Organization and membership HTTP endpoints."""

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.modules.authorization.dependencies import (
    require_organization_membership,
    require_permission,
)
from app.modules.authorization.models import Permission, Role, RolePermission
from app.modules.identity.dependencies import CurrentUser
from app.modules.identity.models import User
from app.modules.organizations.dependencies import OrganizationContext
from app.modules.organizations.models import Membership, OrganizationInvitation
from app.modules.organizations.schemas import (
    CurrentOrganizationContextResponse,
    InvitationAccept,
    InvitationCreate,
    InvitationResponse,
    MembershipResponse,
    MembershipRoleUpdate,
    MembershipStatusUpdate,
    MemberUserResponse,
    OrganizationCreate,
    OrganizationMemberResponse,
    OrganizationResponse,
    OrganizationRoleOption,
    OrganizationRoleResponse,
)
from app.modules.organizations.service import OrganizationService

router = APIRouter(tags=["Organizations"])


@router.post(
    "/organizations",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_organization(
    data: OrganizationCreate,
    user: CurrentUser,
    db: Session = Depends(get_db),
) -> OrganizationResponse:
    """Create an organization and assign its initial owner."""

    owner_role = db.scalar(
        select(Role).where(
            Role.code == "OWNER",
            Role.organization_id.is_(None),
            Role.is_system.is_(True),
        )
    )

    if owner_role is None:
        raise ApplicationError(
            code="authorization_configuration_error",
            status_code=503,
        )

    organization = OrganizationService(db).create_organization(
        user=user,
        name=data.name,
        owner_role_id=owner_role.id,
    )

    return OrganizationResponse.model_validate(organization)


@router.get(
    "/organizations",
    response_model=list[OrganizationResponse],
)
def list_organizations(
    user: CurrentUser,
    db: Session = Depends(get_db),
) -> list[OrganizationResponse]:
    """List organizations accessible to the current user."""

    organizations = OrganizationService(db).list_user_organizations(user.id)

    return [OrganizationResponse.model_validate(item) for item in organizations]


@router.get(
    "/organizations/current/members",
    response_model=list[OrganizationMemberResponse],
)
def list_members(
    context: OrganizationContext = Depends(require_permission("organization:members:read")),
    db: Session = Depends(get_db),
) -> list[OrganizationMemberResponse]:
    """List members with their public identity and assigned role."""

    statement = (
        select(Membership, User, Role)
        .join(User, User.id == Membership.user_id)
        .join(Role, Role.id == Membership.role_id)
        .where(Membership.organization_id == context.organization.id)
        .order_by(User.full_name)
    )

    records = db.execute(statement).all()

    return [
        OrganizationMemberResponse.model_validate(
            {
                "id": membership.id,
                "organization_id": membership.organization_id,
                "user_id": membership.user_id,
                "status": membership.status,
                "created_at": membership.created_at,
                "user": MemberUserResponse.model_validate(user),
                "role": OrganizationRoleResponse.model_validate(role),
            }
        )
        for membership, user, role in records
    ]


@router.post(
    "/organizations/current/invitations",
    response_model=InvitationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_invitation(
    data: InvitationCreate,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("organization:members:invite")),
    db: Session = Depends(get_db),
) -> InvitationResponse:
    """Invite a user to the active organization."""

    role = db.get(Role, data.role_id)

    # Invitations may only assign built-in non-owner roles.
    if (
        role is None
        or not role.is_system
        or role.organization_id is not None
        or role.code == "OWNER"
    ):
        raise ApplicationError(
            code="permission_denied",
            status_code=403,
        )

    # Create the invitation.
    # The raw token is intentionally not exposed by this endpoint.
    invitation, _ = OrganizationService(db).create_invitation(
        organization_id=context.organization.id,
        invited_by_user_id=user.id,
        email=str(data.email),
        role_id=role.id,
    )

    # Return only public invitation information.
    # Token delivery is handled by the notification system.
    return InvitationResponse(
        id=invitation.id,
        organization_id=invitation.organization_id,
        email=invitation.email,
        role_id=invitation.role_id,
        expires_at=invitation.expires_at,
    )


@router.post(
    "/invitations/accept",
    response_model=MembershipResponse,
)
def accept_invitation(
    data: InvitationAccept,
    user: CurrentUser,
    db: Session = Depends(get_db),
) -> MembershipResponse:
    """Accept an invitation using the authenticated account."""

    membership = OrganizationService(db).accept_invitation(
        user=user,
        raw_token=data.token,
    )

    return MembershipResponse.model_validate(membership)


@router.patch(
    "/organizations/current/members/{membership_id}/status",
    response_model=MembershipResponse,
)
def update_member_status(
    membership_id: uuid.UUID,
    data: MembershipStatusUpdate,
    context: OrganizationContext = Depends(require_permission("organization:members:suspend")),
    db: Session = Depends(get_db),
) -> MembershipResponse:
    """Activate or suspend an organization member."""

    membership = OrganizationService(db).update_membership_status(
        organization_id=context.organization.id,
        membership_id=membership_id,
        new_status=data.status,
        actor_user_id=context.membership.user_id,
    )

    return MembershipResponse.model_validate(membership)


@router.patch(
    "/organizations/current/members/{membership_id}/role",
    response_model=MembershipResponse,
)
def update_member_role(
    membership_id: uuid.UUID,
    data: MembershipRoleUpdate,
    context: OrganizationContext = Depends(require_permission("organization:roles:assign")),
    db: Session = Depends(get_db),
) -> MembershipResponse:
    """Change an active member's organization role."""

    membership = OrganizationService(db).update_membership_role(
        organization_id=context.organization.id,
        membership_id=membership_id,
        new_role_id=data.role_id,
        actor_user_id=context.membership.user_id,
    )

    return MembershipResponse.model_validate(membership)


@router.get(
    "/organizations/current/context",
    response_model=CurrentOrganizationContextResponse,
)
def get_current_organization_context(
    context: OrganizationContext = Depends(require_organization_membership()),
    db: Session = Depends(get_db),
) -> CurrentOrganizationContextResponse:
    """Return the validated organization and effective RBAC permissions."""

    role = db.get(Role, context.membership.role_id)

    if role is None:
        raise ApplicationError(
            code="authorization_configuration_error",
            status_code=503,
        )

    permission_statement = (
        select(Permission.code)
        .join(
            RolePermission,
            RolePermission.permission_id == Permission.id,
        )
        .where(RolePermission.role_id == role.id)
        .order_by(Permission.code)
    )

    permissions = list(db.scalars(permission_statement).all())

    return CurrentOrganizationContextResponse(
        organization=OrganizationResponse.model_validate(
            context.organization
        ),
        membership=MembershipResponse.model_validate(
            context.membership
        ),
        role_code=role.code,
        role_name=role.name,
        permissions=permissions,
    )


@router.get(
    "/organizations/current/roles",
    response_model=list[OrganizationRoleOption],
)
def list_assignable_roles(
    context: OrganizationContext = Depends(require_permission("organization:members:invite")),
    db: Session = Depends(get_db),
) -> list[OrganizationRoleOption]:
    """List system roles that can be assigned to invited members."""

    statement = (
        select(Role)
        .where(
            Role.is_system.is_(True),
            Role.organization_id.is_(None),
            Role.code != "OWNER",
        )
        .order_by(Role.code)
    )

    roles = db.scalars(statement).all()

    return [OrganizationRoleOption.model_validate(role) for role in roles]


@router.get(
    "/organizations/current/invitations",
    response_model=list[InvitationResponse],
)
def list_pending_invitations(
    context: OrganizationContext = Depends(require_permission("organization:members:invite")),
    db: Session = Depends(get_db),
) -> list[InvitationResponse]:
    """List non-expired, non-revoked invitations in the active organization."""

    now = datetime.now(UTC)

    statement = (
        select(OrganizationInvitation)
        .where(
            OrganizationInvitation.organization_id == context.organization.id,
            OrganizationInvitation.accepted_at.is_(None),
            OrganizationInvitation.revoked_at.is_(None),
            OrganizationInvitation.expires_at > now,
        )
        .order_by(OrganizationInvitation.created_at.desc())
    )

    invitations = db.scalars(statement).all()

    # Explicitly map ORM objects to the public response schema.
    # Do not expose token_hash or encrypted_token.
    return [
        InvitationResponse(
            id=invitation.id,
            organization_id=invitation.organization_id,
            email=invitation.email,
            role_id=invitation.role_id,
            expires_at=invitation.expires_at,
        )
        for invitation in invitations
    ]


@router.delete(
    "/organizations/current/invitations/{invitation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def revoke_invitation(
    invitation_id: uuid.UUID,
    context: OrganizationContext = Depends(require_permission("organization:members:invite")),
    db: Session = Depends(get_db),
) -> None:
    """Revoke an invitation belonging to the active organization."""

    invitation = db.scalar(
        select(OrganizationInvitation).where(
            OrganizationInvitation.id == invitation_id,
            OrganizationInvitation.organization_id == context.organization.id,
            OrganizationInvitation.accepted_at.is_(None),
            OrganizationInvitation.revoked_at.is_(None),
        )
    )

    if invitation is None:
        raise ApplicationError(
            code="resource_not_found",
            status_code=404,
        )

    invitation.revoked_at = datetime.now(UTC)

    db.commit()
