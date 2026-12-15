"""Organization-scoped immutable audit event model."""

import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class AuditEvent(Base):
    """Append-only record of a relevant business or security operation."""

    __tablename__ = "audit_events"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )

    # NULL is reserved for explicitly identified system-generated events.
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # Polymorphic resource identification.
    # Examples: workflow, approval_request, task, membership.
    resource_type: Mapped[str] = mapped_column(
        String(60),
        nullable=False,
    )

    resource_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    # SUCCESS or FAILURE.
    outcome: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    # Only sanitized business metadata is allowed here.
    # Passwords, tokens, secrets and authentication headers must never
    # be persisted in this field.
    event_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=True,
    )

    # Optional correlation identifier for related operations.
    correlation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_audit_events_actor_membership",
        ),
        CheckConstraint(
            "outcome IN ('SUCCESS', 'FAILURE')",
            name="ck_audit_events_outcome",
        ),
        Index(
            "ix_audit_events_org_created",
            "organization_id",
            "created_at",
        ),
        Index(
            "ix_audit_events_org_actor_created",
            "organization_id",
            "actor_user_id",
            "created_at",
        ),
        Index(
            "ix_audit_events_org_resource",
            "organization_id",
            "resource_type",
            "resource_id",
        ),
        Index(
            "ix_audit_events_org_action_created",
            "organization_id",
            "action",
            "created_at",
        ),
    )
