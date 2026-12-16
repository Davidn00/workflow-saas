"""REST endpoints for asynchronous exports."""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, Header, Response, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.db.session import get_db
from app.modules.authorization.dependencies import require_permission
from app.modules.exports.models import ExportArtifact
from app.modules.exports.schemas import ExportRequest
from app.modules.identity.dependencies import CurrentUser
from app.modules.jobs.schemas import BackgroundJobResponse
from app.modules.jobs.service import JobService
from app.modules.organizations.dependencies import OrganizationContext

router = APIRouter(
    prefix="/exports",
    tags=["Exports"],
)

settings = get_settings()


@router.post(
    "/tasks",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=BackgroundJobResponse,
)
def request_task_export(
    data: ExportRequest,
    user: CurrentUser,
    idempotency_key: str = Header(
        alias="Idempotency-Key",
        min_length=16,
        max_length=150,
    ),
    context: OrganizationContext = Depends(require_permission("task:export")),
    db: Session = Depends(get_db),
) -> BackgroundJobResponse:
    """Schedule a task export without blocking the HTTP request."""

    job = JobService(
        db=db,
        organization_id=context.organization.id,
        actor_id=user.id,
    ).create_job(
        job_type="EXPORT_TASKS",
        payload={
            "format": data.format,
            "status": data.status,
        },
        idempotency_key=idempotency_key,
    )

    return BackgroundJobResponse.model_validate(job)


@router.get(
    "/{export_id}/download",
)
def download_export(
    export_id: uuid.UUID,
    user: CurrentUser,
    context: OrganizationContext = Depends(require_permission("task:export")),
    db: Session = Depends(get_db),
) -> Response:
    """Download an authorized, non-expired export."""

    artifact = db.scalar(
        select(ExportArtifact).where(
            ExportArtifact.id == export_id,
            ExportArtifact.organization_id == context.organization.id,
            ExportArtifact.status == "READY",
        )
    )

    if artifact is None:
        raise ApplicationError("resource_not_found", 404)

    if artifact.requested_by_user_id != user.id:
        raise ApplicationError("resource_not_found", 404)

    from datetime import UTC, datetime

    if artifact.expires_at <= datetime.now(UTC):
        raise ApplicationError("resource_not_found", 404)

    root = Path(settings.export_directory).resolve()
    path = Path(artifact.storage_path).resolve()

    # Prevent path traversal and unauthorized filesystem access.
    if root not in path.parents or not path.is_file():
        raise ApplicationError("resource_not_found", 404)

    media_type = (
        "text/csv"
        if artifact.format == "csv"
        else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    return FileResponse(
        path=path,
        filename=artifact.file_name,
        media_type=media_type,
    )
