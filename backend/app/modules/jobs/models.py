"""Persistent background job records."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class BackgroundJob(Base):
    """Track asynchronous execution independently from Celery."""

    __tablename__ = "background_jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # Organization-owned jobs must always belong to a tenant.
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=True,
    )

    # The initiating user can disappear without invalidating the job.
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Allowlisted operation identifier, never a Python function name.
    job_type: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="QUEUED",
        server_default="QUEUED",
    )

    # Idempotency key prevents duplicate job creation.
    idempotency_key: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    # Only validated, non-sensitive business parameters belong here.
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    # Structured output, never credentials or access tokens.
    result: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )

    error_code: Mapped[str | None] = mapped_column(
        String(80),
        nullable=True,
    )

    # Public error message must not contain stack traces or secrets.
    error_message: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    max_attempts: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=5,
        server_default="5",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('QUEUED', 'RUNNING', 'SUCCEEDED', 'FAILED', 'CANCELLED')",
            name="ck_background_jobs_status",
        ),
        CheckConstraint(
            "attempts >= 0 AND max_attempts >= 1",
            name="ck_background_jobs_attempts",
        ),
        UniqueConstraint(
            "organization_id",
            "idempotency_key",
            name="uq_background_jobs_org_idempotency",
        ),
        # Required so child tables (e.g. export_artifacts) can declare a
        # composite FK (organization_id, job_id) that enforces tenant ownership.
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_background_jobs_org_id",
        ),
        Index(
            "ix_background_jobs_org_created",
            "organization_id",
            "created_at",
        ),
        Index(
            "ix_background_jobs_status_created",
            "status",
            "created_at",
        ),
    )
