"""REST endpoints for background job tracking."""

import uuid
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.authorization.dependencies import require_permission
from app.modules.identity.dependencies import CurrentUser
from app.modules.jobs.schemas import BackgroundJobResponse
from app.modules.jobs.service import JobService
from app.modules.organizations.dependencies import OrganizationContext

router = APIRouter(
    prefix="/jobs",
    tags=["Background Jobs"],
)


@router.get(
    "/{job_id}",
    response_model=BackgroundJobResponse,
)
def get_job(
    job_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:export")),
    db: Session = Depends(get_db),
) -> BackgroundJobResponse:
    """Retrieve the execution status of an organization export job."""

    service = JobService(
        db=db,
        organization_id=context.organization.id,
        actor_id=user.id,
    )

    job = service.get_job(job_id)

    # Only the initiating user or a management role can inspect the job.
    if job.actor_user_id != user.id and context.membership.role.code not in {
        "OWNER",
        "ADMIN",
        "MANAGER",
    }:
        from app.core.exceptions import ApplicationError

        raise ApplicationError("resource_not_found", 404)

    return BackgroundJobResponse.model_validate(job)


@router.get(
    "",
)
def list_jobs(
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:export")),
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> dict[str, Any]:
    """List background jobs inside the active organization."""

    result = JobService(
        db=db,
        organization_id=context.organization.id,
        actor_id=user.id,
    ).list_jobs(
        page=page,
        page_size=page_size,
    )

    # Members with export permission may only see their own records.
    if context.membership.role.code not in {"OWNER", "ADMIN", "MANAGER"}:
        result["items"] = [item for item in result["items"] if item.actor_user_id == user.id]

    return result
