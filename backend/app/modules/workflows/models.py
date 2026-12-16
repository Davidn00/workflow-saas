"""Workflow and approval SQLAlchemy models.

This module defines organization-scoped workflow definitions, immutable
published versions, approval requests, approval steps, and decisions.

All relationships between tenant-owned records use composite foreign keys
to prevent cross-organization references at database level.
"""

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


class Workflow(Base):
    """Editable workflow definition owned by an organization."""

    __tablename__ = "workflows"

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

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # DRAFT workflows can be edited. ARCHIVED workflows cannot be used
    # to create new approval requests.
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="DRAFT",
        server_default="DRAFT",
    )

    # The editable definition is separate from published snapshots.
    # Its structure is validated by WorkflowService before publishing.
    definition: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    # Optimistic concurrency for concurrent draft modifications.
    version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )

    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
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

    __mapper_args__ = {
        "version_id_col": version,
    }

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_workflows_organization_id",
        ),
        ForeignKeyConstraint(
            ["organization_id", "created_by_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_workflows_creator_membership",
        ),
        CheckConstraint(
            "status IN ('DRAFT', 'PUBLISHED', 'ARCHIVED')",
            name="ck_workflows_status",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_workflows_version_positive",
        ),
        Index(
            "ix_workflows_org_status",
            "organization_id",
            "status",
        ),
    )


class WorkflowVersion(Base):
    """Immutable published snapshot of a workflow definition."""

    __tablename__ = "workflow_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    workflow_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    version_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    # Complete immutable snapshot of the definition at publication time.
    definition_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
    )

    published_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_workflow_versions_organization_id",
        ),
        UniqueConstraint(
            "organization_id",
            "workflow_id",
            "version_number",
            name="uq_workflow_versions_number",
        ),
        ForeignKeyConstraint(
            ["organization_id", "workflow_id"],
            ["workflows.organization_id", "workflows.id"],
            name="fk_workflow_versions_workflow_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "published_by_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_workflow_versions_publisher_membership",
        ),
        CheckConstraint(
            "version_number >= 1",
            name="ck_workflow_versions_number_positive",
        ),
        Index(
            "ix_workflow_versions_org_workflow",
            "organization_id",
            "workflow_id",
            "version_number",
        ),
    )


class ApprovalRequest(Base):
    """Approval request created from a published workflow version."""

    __tablename__ = "approval_requests"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    workflow_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    requester_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Business information captured when the request is submitted.
    # It is independent from future changes to the source workflow.
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
    )

    # Zero-based index of the currently active sequential step.
    current_step_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    cancellation_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    # Protect simultaneous decisions and cancellation attempts.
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
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_approval_requests_organization_id",
        ),
        ForeignKeyConstraint(
            ["organization_id", "workflow_version_id"],
            ["workflow_versions.organization_id", "workflow_versions.id"],
            name="fk_approval_requests_workflow_version_tenant",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "requester_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_approval_requests_requester_membership",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED', 'CANCELLED')",
            name="ck_approval_requests_status",
        ),
        CheckConstraint(
            "current_step_index >= 0",
            name="ck_approval_requests_step_index",
        ),
        CheckConstraint(
            "version >= 1",
            name="ck_approval_requests_version_positive",
        ),
        Index(
            "ix_approval_requests_org_status_created",
            "organization_id",
            "status",
            "created_at",
        ),
        Index(
            "ix_approval_requests_org_requester",
            "organization_id",
            "requester_user_id",
        ),
    )


class ApprovalStep(Base):
    """Individual sequential approval step instantiated for a request."""

    __tablename__ = "approval_steps"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    step_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    approver_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
    )

    # Evaluated condition snapshot, if the definition includes one.
    condition_result: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
        server_default="true",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    activated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint(
            "step_index >= 0",
            name="ck_approval_steps_index",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED', 'SKIPPED')",
            name="ck_approval_steps_status",
        ),
        ForeignKeyConstraint(
            ["organization_id", "request_id"],
            ["approval_requests.organization_id", "approval_requests.id"],
            name="fk_approval_steps_request_tenant",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["organization_id", "approver_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_approval_steps_approver_membership",
        ),
        # Target of composite FKs from other tenant-scoped tables.
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_approval_steps_organization_id",
        ),
        # Target of approval_decisions.fk_approval_decisions_step_request_tenant.
        UniqueConstraint(
            "organization_id",
            "id",
            "request_id",
            name="uq_approval_steps_org_id_request",
        ),
        UniqueConstraint(
            "organization_id",
            "request_id",
            "step_index",
            name="uq_approval_steps_request_index",
        ),
        Index(
            "ix_approval_steps_org_request_status",
            "organization_id",
            "request_id",
            "status",
        ),
        Index(
            "ix_approval_steps_org_approver",
            "organization_id",
            "approver_user_id",
            "status",
        ),
    )


class ApprovalDecision(Base):
    """Append-only record of an individual approval decision."""

    __tablename__ = "approval_decisions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    step_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    decision: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    comment: Mapped[str | None] = mapped_column(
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
            ["organization_id", "request_id"],
            ["approval_requests.organization_id", "approval_requests.id"],
            name="fk_approval_decisions_request_tenant",
            ondelete="CASCADE",
        ),
        # Ensure the decision's step belongs to the same approval request.
        ForeignKeyConstraint(
            ["organization_id", "step_id", "request_id"],
            [
                "approval_steps.organization_id",
                "approval_steps.id",
                "approval_steps.request_id",
            ],
            name="fk_approval_decisions_step_request_tenant",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_approval_decisions_actor_membership",
        ),
        UniqueConstraint(
            "organization_id",
            "step_id",
            "actor_user_id",
            name="uq_approval_decisions_step_actor",
        ),
        CheckConstraint(
            "decision IN ('APPROVED', 'REJECTED')",
            name="ck_approval_decisions_result",
        ),
        Index(
            "ix_approval_decisions_org_request_created",
            "organization_id",
            "request_id",
            "created_at",
        ),
    )
