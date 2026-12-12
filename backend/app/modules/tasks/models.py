"""Task management SQLAlchemy models.

Tasks, comments, and history entries are organization-scoped.
Composite foreign keys protect tenant relationships at database level.
"""

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class Task(Base):
    """An operational task owned by an organization."""

    __tablename__ = "tasks"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
    )

    # Creator and assignee are always organization members.
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    assigned_to_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    # Optional CRM relationships. Both must belong to this tenant.
    customer_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    deal_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    priority: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="MEDIUM",
        server_default="MEDIUM",
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="TODO",
        server_default="TODO",
    )

    due_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Required explanation when the task transitions to COMPLETED.
    completion_note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Optimistic concurrency control.
    # SQLAlchemy includes this column in UPDATE conditions.
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    __mapper_args__ = {
        "version_id_col": version,
    }

    __table_args__ = (
        # Required for tenant-safe references from child tables.
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_tasks_organization_id",
        ),
        # Creator must belong to the same organization.
        ForeignKeyConstraint(
            ["organization_id", "created_by_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_tasks_creator_membership",
        ),
        # Assignee must belong to the same organization.
        ForeignKeyConstraint(
            ["organization_id", "assigned_to_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_tasks_assignee_membership",
        ),
        # A task cannot reference a customer from another tenant.
        ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            name="fk_tasks_customer_tenant",
            ondelete="RESTRICT",
        ),
        # A task cannot reference an opportunity from another tenant.
        ForeignKeyConstraint(
            ["organization_id", "deal_id"],
            ["deals.organization_id", "deals.id"],
            name="fk_tasks_deal_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint(
            "priority IN ('LOW', 'MEDIUM', 'HIGH', 'URGENT')",
            name="ck_tasks_priority",
        ),
        CheckConstraint(
            "status IN ('TODO', 'IN_PROGRESS', 'BLOCKED', 'COMPLETED', 'CANCELLED')",
            name="ck_tasks_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_tasks_version_positive",
        ),
        # An explicitly completed task must have its completion timestamp
        # and an explanation. The service enforces the transition rules too.
        CheckConstraint(
            "(status != 'COMPLETED') OR (completed_at IS NOT NULL AND completion_note IS NOT NULL)",
            name="ck_tasks_completion_requirements",
        ),
        Index(
            "ix_tasks_org_status_due",
            "organization_id",
            "status",
            "due_at",
        ),
        Index(
            "ix_tasks_org_assignee_status",
            "organization_id",
            "assigned_to_user_id",
            "status",
        ),
        Index(
            "ix_tasks_org_priority_created",
            "organization_id",
            "priority",
            "created_at",
        ),
        Index(
            "ix_tasks_org_customer",
            "organization_id",
            "customer_id",
        ),
        Index(
            "ix_tasks_org_deal",
            "organization_id",
            "deal_id",
        ),
    )


class TaskComment(Base):
    """A comment associated with a task."""

    __tablename__ = "task_comments"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    author_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    body: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "task_id"],
            ["tasks.organization_id", "tasks.id"],
            ondelete="CASCADE",
            name="fk_task_comments_task_tenant",
        ),
        ForeignKeyConstraint(
            ["organization_id", "author_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_task_comments_author_membership",
        ),
        Index(
            "ix_task_comments_org_task_created",
            "organization_id",
            "task_id",
            "created_at",
        ),
    )


class TaskHistory(Base):
    """Immutable record of relevant task changes."""

    __tablename__ = "task_history"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    task_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    # Examples: CREATED, UPDATED, ASSIGNED, STATUS_CHANGED, REOPENED.
    action: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    # JSON serialized by the application. Stores old/new values.
    changes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "task_id"],
            ["tasks.organization_id", "tasks.id"],
            ondelete="CASCADE",
            name="fk_task_history_task_tenant",
        ),
        ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_task_history_actor_membership",
        ),
        Index(
            "ix_task_history_org_task_created",
            "organization_id",
            "task_id",
            "created_at",
        ),
    )
