"""Periodic background task schedule."""

from celery.schedules import crontab

from app.workers.celery_app import celery_app

celery_app.conf.beat_schedule = {
    # Publish pending transactional outbox records frequently.
    "publish-pending-outbox-events": {
        "task": "app.modules.outbox.tasks.publish_pending_events",
        "schedule": 15.0,
        "options": {
            "queue": "outbox",
        },
    },
    # Process upcoming task due-date reminders.
    "process-due-reminders": {
        "task": "app.modules.notifications.tasks.process_due_reminders",
        "schedule": crontab(minute="*/15"),
        "options": {
            "queue": "reminders",
        },
    },
    # Remove expired export files.
    "cleanup-expired-exports": {
        "task": "app.modules.exports.tasks.cleanup_expired_exports",
        "schedule": crontab(hour=3, minute=0),
        "options": {
            "queue": "exports",
        },
    },
}
