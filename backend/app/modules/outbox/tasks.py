"""Celery tasks responsible for publishing transactional outbox events."""

from datetime import UTC, datetime, timedelta

from celery import shared_task
from sqlalchemy import select

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.modules.outbox.models import OutboxEvent
from app.workers.celery_app import celery_app

settings = get_settings()

# Only registered, internal task names can be published.
EVENT_TASKS = {
    "BACKGROUND_JOB_REQUESTED": (
        "app.modules.jobs.tasks.execute_background_job",
        "default",
    ),
    "EXPORT_REQUESTED": (
        "app.modules.exports.tasks.generate_export",
        "exports",
    ),
    "EMAIL_REQUESTED": (
        "app.modules.notifications.tasks.send_email",
        "notifications",
    ),
    "IDENTITY_EMAIL_REQUESTED": (
        "app.modules.notifications.tasks.process_identity_email",
        "notifications",
    ),
}


@shared_task(
    name="app.modules.outbox.tasks.publish_pending_events",
    max_retries=5,
)
def publish_pending_events() -> dict[str, int]:
    """Publish pending events using row-level database locking."""

    published = 0
    failed = 0

    # Each batch has its own transaction.
    with SessionLocal() as db:
        events = db.scalars(
            select(OutboxEvent)
            .where(
                OutboxEvent.status == "PENDING",
                OutboxEvent.next_attempt_at <= datetime.now(UTC),
            )
            .order_by(OutboxEvent.created_at)
            .limit(settings.outbox_batch_size)
            .with_for_update(skip_locked=True)
        ).all()

        for event in events:
            task_definition = EVENT_TASKS.get(event.event_type)

            if task_definition is None:
                event.status = "FAILED"
                event.last_error = "Unsupported event type."
                failed += 1
                continue

            task_name, queue_name = task_definition

            try:
                # Publish only the stable event ID, never arbitrary
                # executable code or user-controlled task names.
                celery_app.send_task(
                    task_name,
                    args=[str(event.id)],
                    queue=queue_name,
                )

                event.status = "PUBLISHED"
                event.published_at = datetime.now(UTC)
                event.attempts += 1
                published += 1

            except Exception as exc:
                event.attempts += 1
                event.last_error = type(exc).__name__

                if event.attempts >= event.max_attempts:
                    event.status = "FAILED"
                    failed += 1
                else:
                    delay = min(2**event.attempts * 5, 600)

                    event.next_attempt_at = datetime.now(UTC) + timedelta(seconds=delay)

        db.commit()

    return {
        "published": published,
        "failed": failed,
    }
