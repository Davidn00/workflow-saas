"""Persistent export artifact records."""

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def utc_now() -> datetime:
    """Return current UTC time."""
    return datetime.now(UTC)


class ExportArtifact(Base):
    """Private generated file associated with a background job."""

    __tablename__ = "export_artifacts"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        unique=True,
    )

    requested_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # Absolute filesystem paths are internal implementation details.
    # They must never be accepted from an HTTP request.
    storage_path: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
    )

    format: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="READY",
        server_default="READY",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "job_id"],
            ["background_jobs.organization_id", "background_jobs.id"],
            name="fk_export_artifacts_job_tenant",
        ),
        CheckConstraint(
            "format IN ('csv', 'xlsx')",
            name="ck_export_artifacts_format",
        ),
        CheckConstraint(
            "status IN ('READY', 'EXPIRED', 'FAILED')",
            name="ck_export_artifacts_status",
        ),
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_export_artifacts_org_id",
        ),
        Index(
            "ix_export_artifacts_org_expiration",
            "organization_id",
            "expires_at",
        ),
    )
