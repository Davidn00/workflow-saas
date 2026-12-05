"""Organization context and tenant authorization dependencies."""

import uuid
from typing import Annotated

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.modules.identity.dependencies import CurrentUser
from app.modules.organizations.models import (
    Membership,
    Organization,
)


class OrganizationContext:
    """Validated organization context for a request."""

    def __init__(
        self,
        organization: Organization,
        membership: Membership,
    ) -> None:
        self.organization = organization
        self.membership = membership


def get_active_organization(
    user: CurrentUser,
    db: Session = Depends(get_db),
    organization_id: Annotated[
        str,
        Header(alias="X-Organization-ID"),
    ] = "",
) -> OrganizationContext:
    """Validate the requested organization against active membership."""

    try:
        parsed_id = uuid.UUID(organization_id)

    except ValueError:
        raise ApplicationError(
            code="invalid_organization_context",
            status_code=400,
        ) from None

    membership = db.scalar(
        select(Membership).where(
            Membership.organization_id == parsed_id,
            Membership.user_id == user.id,
            Membership.status == "ACTIVE",
        )
    )

    if membership is None:
        raise ApplicationError(
            code="permission_denied",
            status_code=403,
        )

    organization = db.get(Organization, parsed_id)

    if organization is None or not organization.is_active:
        raise ApplicationError(
            code="resource_not_found",
            status_code=404,
        )

    return OrganizationContext(
        organization=organization,
        membership=membership,
    )


ActiveOrganization = Annotated[
    OrganizationContext,
    Depends(get_active_organization),
]
