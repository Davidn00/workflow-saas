"""Application service for background job lifecycle management."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import ApplicationError
from app.modules.jobs.models import BackgroundJob
from app.modules.outbox.service import OutboxService

SUPPORTED_JOB_TYPES = {
    "EXPORT_TASKS",
}


def utc_now() -> datetime:
    """Return the current UTC timestamp."""
    return datetime.now(UTC)


class JobService:
    """Manage organization-scoped background jobs."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
        actor_id: uuid.UUID,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.actor_id = actor_id

    def create_job(
        self,
        *,
        job_type: str,
        payload: dict[str, Any],
        idempotency_key: str,
    ) -> BackgroundJob:
        """Create a job with a stable idempotency key."""

        if job_type not in SUPPORTED_JOB_TYPES:
            raise ApplicationError("validation_error", 422)

        existing = self.db.scalar(
            select(BackgroundJob).where(
                BackgroundJob.organization_id == self.organization_id,
                BackgroundJob.idempotency_key == idempotency_key,
            )
        )

        if existing is not None:
            # Reusing a key with different parameters is a conflict.
            if existing.job_type != job_type or existing.payload != payload:
                raise ApplicationError("resource_conflict", 409)

            return existing

        job = BackgroundJob(
            organization_id=self.organization_id,
            actor_user_id=self.actor_id,
            job_type=job_type,
            status="QUEUED",
            idempotency_key=idempotency_key,
            payload=payload,
            max_attempts=5,
        )

        self.db.add(job)

        try:
            # Generate the job identifier before publishing the event.
            self.db.flush()

            # Persist the dispatch request in the same transaction.
            # If PostgreSQL rolls back, neither record becomes visible.
            OutboxService(self.db).enqueue(
                event_type="EXPORT_REQUESTED",
                deduplication_key=f"background-job:{job.id}",
                organization_id=self.organization_id,
                payload={
                    "job_id": str(job.id),
                },
            )
            self.db.commit()
            self.db.refresh(job)

        except IntegrityError:
            # Another request may have inserted the same key concurrently.
            self.db.rollback()

            existing = self.db.scalar(
                select(BackgroundJob).where(
                    BackgroundJob.organization_id == self.organization_id,
                    BackgroundJob.idempotency_key == idempotency_key,
                )
            )

            if existing is not None:
                if existing.job_type != job_type or existing.payload != payload:
                    raise ApplicationError("resource_conflict", 409) from None

                return existing

            raise ApplicationError("resource_conflict", 409) from None

        return job

    def get_job(self, job_id: uuid.UUID) -> BackgroundJob:
        """Retrieve a job without exposing other organizations."""

        job = self.db.scalar(
            select(BackgroundJob).where(
                BackgroundJob.id == job_id,
                BackgroundJob.organization_id == self.organization_id,
            )
        )

        if job is None:
            raise ApplicationError("resource_not_found", 404)

        return job

    def list_jobs(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        """List only jobs belonging to the active organization."""

        from sqlalchemy import func

        statement = select(BackgroundJob).where(
            BackgroundJob.organization_id == self.organization_id,
        )

        total = self.db.scalar(select(func.count()).select_from(statement.subquery())) or 0

        records = self.db.scalars(
            statement.order_by(
                BackgroundJob.created_at.desc(),
                BackgroundJob.id.desc(),
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()

        return {
            "items": list(records),
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "total_pages": (total + page_size - 1) // page_size if total else 0,
            },
        }
