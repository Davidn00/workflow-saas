"""Central Celery application configuration.

Celery workers run independently from the FastAPI process.
PostgreSQL remains the source of truth for business job state.
"""

from celery import Celery
from celery.signals import worker_process_init
from kombu import Exchange, Queue

# Register all SQLAlchemy models before Celery tasks use the ORM.
import app.db.base  # noqa: F401
from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "workflow_saas",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "app.modules.jobs.tasks",
        "app.modules.outbox.tasks",
        "app.modules.notifications.tasks",
        "app.modules.exports.tasks",
        "app.modules.assistants.tasks",
    ],
)

celery_app.conf.update(
    # ------------------------------------------------------
    # Serialization
    # ------------------------------------------------------
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # ------------------------------------------------------
    # Reliability
    # ------------------------------------------------------
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    # Track execution states in Redis.
    task_track_started=True,
    # Do not retain task results indefinitely.
    result_expires=3600,
    # Avoid silently discarding unavailable queues.
    task_create_missing_queues=False,
    # ------------------------------------------------------
    # Execution limits
    # ------------------------------------------------------
    task_soft_time_limit=settings.celery_task_soft_time_limit,
    task_time_limit=settings.celery_task_time_limit,
    # ------------------------------------------------------
    # Timezone
    # ------------------------------------------------------
    timezone="UTC",
    enable_utc=True,
    # ------------------------------------------------------
    # Queue definitions
    # ------------------------------------------------------
    task_queues=(
        Queue("default", Exchange("default"), routing_key="default"),
        Queue("notifications", Exchange("notifications"), routing_key="notifications"),
        Queue("exports", Exchange("exports"), routing_key="exports"),
        Queue("outbox", Exchange("outbox"), routing_key="outbox"),
        Queue("reminders", Exchange("reminders"), routing_key="reminders"),
        Queue("ai", Exchange("ai"), routing_key="ai"),
    ),
    task_default_queue="default",
    task_default_exchange="default",
    task_default_routing_key="default",
    task_routes={
        "app.modules.jobs.tasks.execute_background_job": {
            "queue": "default",
        },
        "app.modules.outbox.tasks.publish_pending_events": {
            "queue": "outbox",
        },
        "app.modules.outbox.tasks.dispatch_outbox_event": {
            "queue": "outbox",
        },
        "app.modules.notifications.tasks.send_email": {
            "queue": "notifications",
        },
        "app.modules.notifications.tasks.process_identity_email": {
            "queue": "notifications",
        },
        "app.modules.exports.tasks.generate_export": {
            "queue": "exports",
        },
        "app.modules.exports.tasks.cleanup_expired_exports": {
            "queue": "exports",
        },
        "app.modules.notifications.tasks.process_due_reminders": {
            "queue": "reminders",
        },
        # Future AI indexing must never consume normal worker capacity.
        "app.modules.jobs.tasks.index_ai_document": {
            "queue": "ai",
        },
        "app.modules.assistants.tasks.index_knowledge_source": {
            "queue": "ai",
        },
    },
    # Celery Beat is configured separately.
    beat_schedule={},
)


@worker_process_init.connect
def configure_worker_process(**kwargs: object) -> None:
    """Ensure worker processes do not inherit application DB connections.

    The SQLAlchemy engine is initialized lazily by the worker's task
    process and each task creates its own database session.
    """
    from app.db.session import engine

    engine.dispose()


# Import the periodic schedule after the Celery application exists.
from app.workers import beat_schedule  # noqa: E402, F401
