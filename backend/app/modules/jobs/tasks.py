"""Generic background job execution entry point.

Only explicitly registered job handlers may be executed.
"""

import uuid

from celery import shared_task
from sqlalchemy import select

from app.db.session import SessionLocal
from app.modules.jobs.models import BackgroundJob
from app.modules.outbox.models import OutboxEvent


@shared_task(
    name="app.modules.jobs.tasks.execute_background_job",
    max_retries=3,
)
def execute_background_job(event_id: str) -> dict[str, str]:
    """Dispatch an explicitly supported background job."""

    from app.modules.exports.tasks import generate_export

    event_uuid = uuid.UUID(event_id)

    with SessionLocal() as db:
        event = db.scalar(
            select(OutboxEvent).where(
                OutboxEvent.id == event_uuid,
            )
        )

        if event is None:
            return {"status": "missing_event"}

        job_id = uuid.UUID(event.payload["job_id"])

        job = db.scalar(
            select(BackgroundJob).where(
                BackgroundJob.id == job_id,
            )
        )

        if job is None:
            return {"status": "missing_job"}

        # Explicit dispatch prevents arbitrary function execution.
        if job.job_type == "EXPORT_TASKS":
            generate_export.apply_async(
                args=(event_id,),
                queue="exports",
            )

            return {"status": "dispatched"}

        job.status = "FAILED"
        job.error_code = "UNSUPPORTED_JOB_TYPE"
        job.error_message = "No handler is registered for this job type."

        db.commit()

        return {"status": "unsupported_job"}
