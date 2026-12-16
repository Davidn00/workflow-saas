"""Background export generation and cleanup tasks."""

import uuid
from datetime import UTC, datetime
from pathlib import Path

from celery import shared_task
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.modules.exports.models import ExportArtifact
from app.modules.exports.service import create_task_export
from app.modules.jobs.models import BackgroundJob
from app.modules.outbox.models import OutboxEvent, ProcessedEvent

settings = get_settings()


def utc_now() -> datetime:
    """Return current UTC time."""
    return datetime.now(UTC)


@shared_task(
    name="app.modules.exports.tasks.generate_export",
    max_retries=5,
    autoretry_for=(OSError,),
    retry_backoff=True,
    retry_backoff_max=600,
    retry_jitter=True,
    soft_time_limit=240,
    time_limit=300,
)
def generate_export(event_id: str) -> dict[str, str]:
    """Generate a task export from a durable background job."""

    event_uuid = uuid.UUID(event_id)

    with SessionLocal() as db:
        event = db.scalar(select(OutboxEvent).where(OutboxEvent.id == event_uuid).with_for_update())

        if event is None:
            return {"status": "missing_event"}

        if db.scalar(
            select(ProcessedEvent.id).where(
                ProcessedEvent.event_id == event_uuid,
            )
        ):
            return {"status": "already_processed"}

        job_id = uuid.UUID(event.payload["job_id"])

        job = db.scalar(select(BackgroundJob).where(BackgroundJob.id == job_id).with_for_update())

        if job is None:
            return {"status": "missing_job"}

        # A previously completed job must not generate a second artifact.
        existing = db.scalar(
            select(ExportArtifact).where(
                ExportArtifact.job_id == job.id,
            )
        )

        if existing is not None:
            job.status = "SUCCEEDED"
            job.result = {
                "export_id": str(existing.id),
                "file_name": existing.file_name,
            }

            db.add(
                ProcessedEvent(
                    event_id=event_uuid,
                    consumer="export_generation",
                )
            )

            db.commit()

            return {"status": "already_generated"}

        if job.status == "SUCCEEDED":
            return {"status": "already_completed"}

        job.status = "RUNNING"
        job.started_at = job.started_at or utc_now()
        job.attempts += 1

        db.commit()

        try:
            artifact = create_task_export(db, job)

            job.status = "SUCCEEDED"
            job.result = {
                "export_id": str(artifact.id),
                "file_name": artifact.file_name,
            }
            job.finished_at = utc_now()

            db.add(
                ProcessedEvent(
                    event_id=event_uuid,
                    consumer="export_generation",
                )
            )

            db.commit()

            return {
                "status": "succeeded",
                "export_id": str(artifact.id),
            }

        except Exception as exc:
            db.rollback()

            failed_job = db.get(BackgroundJob, job_id)

            if failed_job is not None:
                failed_job.attempts += 1
                failed_job.error_code = "EXPORT_FAILED"
                failed_job.error_message = type(exc).__name__

                if failed_job.attempts >= failed_job.max_attempts:
                    failed_job.status = "FAILED"
                    failed_job.finished_at = utc_now()

                else:
                    failed_job.status = "QUEUED"

                db.commit()

            raise


@shared_task(
    name="app.modules.exports.tasks.cleanup_expired_exports",
)
def cleanup_expired_exports() -> dict[str, int]:
    """Delete expired export files and mark their records as expired."""

    deleted = 0

    with SessionLocal() as db:
        artifacts = db.scalars(
            select(ExportArtifact).where(
                ExportArtifact.status == "READY",
                ExportArtifact.expires_at <= utc_now(),
            )
        ).all()

        export_directory = Path(settings.export_directory).resolve()

        for artifact in artifacts:
            path = Path(artifact.storage_path).resolve()

            # Never delete a path outside the export directory.
            if export_directory not in path.parents:
                continue

            try:
                if path.exists():
                    path.unlink()

                artifact.status = "EXPIRED"
                deleted += 1

            except OSError:
                # A future cleanup cycle may retry the deletion.
                continue

        db.commit()

    return {"deleted": deleted}
