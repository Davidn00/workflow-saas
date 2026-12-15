"""Organization and membership HTTP endpoints."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.modules.authorization.dependencies import require_permission
from app.modules.authorization.models import Role
from app.modules.identity.dependencies import CurrentUser
from app.modules.organizations.dependencies import (
    OrganizationContext,
)
from app.modules.organizations.models import Membership
from app.modules.organizations.schemas import (
    InvitationAccept,
    InvitationCreate,
    InvitationResponse,
    MembershipResponse,
    MembershipRoleUpdate,
    MembershipStatusUpdate,
    OrganizationCreate,
    OrganizationResponse,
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
    response_model=list[MembershipResponse],
)
def list_members(
    context: OrganizationContext = Depends(require_permission("organization:members:read")),
    db: Session = Depends(get_db),
) -> list[MembershipResponse]:
    """List members of the validated active organization."""

    statement = select(Membership).where(Membership.organization_id == context.organization.id)

    memberships = db.scalars(statement).all()

    return [MembershipResponse.model_validate(item) for item in memberships]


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
    # Token delivery will be handled by the notification system.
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
