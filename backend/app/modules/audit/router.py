"""REST endpoints for organization audit queries."""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.audit.schemas import (
    AuditEventPage,
    AuditEventResponse,
)
from app.modules.audit.service import AuditService
from app.modules.authorization.dependencies import require_permission
from app.modules.identity.dependencies import CurrentUser
from app.modules.organizations.dependencies import OrganizationContext

router = APIRouter(tags=["Audit"])


@router.get(
    "/audit/events",
    response_model=AuditEventPage,
)
def list_audit_events(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("audit:read")),
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    actor_user_id: uuid.UUID | None = None,
    resource_type: Annotated[str | None, Query(max_length=60)] = None,
    resource_id: uuid.UUID | None = None,
    action: Annotated[str | None, Query(max_length=100)] = None,
    outcome: Annotated[
        str | None,
        Query(pattern="^(SUCCESS|FAILURE)$"),
    ] = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> AuditEventPage:
    """Return filtered audit events from the active organization."""

    result = AuditService(
        db=db,
        organization_id=context.organization.id,
    ).list_events(
        page=page,
        page_size=page_size,
        actor_user_id=actor_user_id,
        resource_type=resource_type,
        resource_id=resource_id,
        action=action,
        outcome=outcome,
        date_from=date_from,
        date_to=date_to,
    )

    return AuditEventPage(
        items=[AuditEventResponse.model_validate(item) for item in result["items"]],
        pagination=result["pagination"],
    )
