
"""Reusable RBAC authorization dependencies."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.modules.authorization.models import (
    Permission,
    RolePermission,
)
from app.modules.identity.dependencies import CurrentUser
from app.modules.organizations.dependencies import (
    ActiveOrganization,
    OrganizationContext,
)


def require_permission(
    permission_code: str,
) -> Callable[..., OrganizationContext]:
    """Build a dependency that requires a specific permission."""

    def permission_dependency(
        user: CurrentUser,
        context: ActiveOrganization,
        db: Session = Depends(get_db),
    ) -> OrganizationContext:
        """Verify the role assigned to the active membership."""

        membership = context.membership

        permission_exists = db.scalar(
            select(Permission.id)
            .join(
                RolePermission,
                RolePermission.permission_id == Permission.id,
            )
            .where(
                RolePermission.role_id == membership.role_id,
                Permission.code == permission_code,
            )
            .limit(1)
        )

        if permission_exists is None:
            raise ApplicationError(
                code="permission_denied",
                status_code=403,
            )

        # Keep an explicit reference to the authenticated actor.
        # The context itself is returned for downstream operations.
        if membership.user_id != user.id:
            raise ApplicationError(
                code="permission_denied",
                status_code=403,
            )

        return context

    return permission_dependency


def require_organization_membership() -> Callable[..., OrganizationContext]:
    """Require an active organization membership."""

    def membership_dependency(
        context: ActiveOrganization,
    ) -> OrganizationContext:
        return context

    return membership_dependency


AuthorizedOrganization = Annotated[
    OrganizationContext,
    Depends(require_organization_membership()),
]
