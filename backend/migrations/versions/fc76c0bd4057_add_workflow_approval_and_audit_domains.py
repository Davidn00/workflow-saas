"""Add workflow, approval and audit domains.

Creates:
- workflows
- workflow_versions
- approval_requests
- approval_steps
- approval_decisions
- audit_events

Published workflow versions, approval decisions and audit events
are protected against UPDATE and DELETE at PostgreSQL level.

Revision ID: fc76c0bd4057
Revises: a52b6c2ec2fd
Create Date: 2026-12-14 15:02:38.509521

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


# Revision identifiers.
revision: str = 'fc76c0bd4057'
down_revision: str | Sequence[str] | None = "a52b6c2ec2fd"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create workflow, approval and audit persistence."""

    # ----------------------------------------------------------
    # Workflow definitions
    # ----------------------------------------------------------

    op.create_table(
        "workflows",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "status",
            sa.String(20),
            server_default="DRAFT",
            nullable=False,
        ),
        sa.Column("definition", sa.JSON(), nullable=False),
        sa.Column(
            "version",
            sa.Integer(),
            server_default="1",
            nullable=False,
        ),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),

        sa.CheckConstraint(
            "status IN ('DRAFT', 'PUBLISHED', 'ARCHIVED')",
            name="ck_workflows_status",
        ),
        sa.CheckConstraint(
            "version >= 1",
            name="ck_workflows_version_positive",
        ),

        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "created_by_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_workflows_creator_membership",
        ),

        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            name="uq_workflows_organization_id",
        ),
    )

    op.create_index(
        "ix_workflows_org_status",
        "workflows",
        ["organization_id", "status"],
    )

    # ----------------------------------------------------------
    # Immutable published versions
    # ----------------------------------------------------------

    op.create_table(
        "workflow_versions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_id", sa.Uuid(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("definition_snapshot", sa.JSON(), nullable=False),
        sa.Column("published_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),

        sa.CheckConstraint(
            "version_number >= 1",
            name="ck_workflow_versions_number_positive",
        ),

        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_id"],
            ["workflows.organization_id", "workflows.id"],
            name="fk_workflow_versions_workflow_tenant",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "published_by_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_workflow_versions_publisher_membership",
        ),

        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            name="uq_workflow_versions_organization_id",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "workflow_id",
            "version_number",
            name="uq_workflow_versions_number",
        ),
    )

    op.create_index(
        "ix_workflow_versions_org_workflow",
        "workflow_versions",
        ["organization_id", "workflow_id", "version_number"],
    )

    # ----------------------------------------------------------
    # Approval requests
    # ----------------------------------------------------------

    op.create_table(
        "approval_requests",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workflow_version_id", sa.Uuid(), nullable=False),
        sa.Column("requester_user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column(
            "status",
            sa.String(20),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column(
            "current_step_index",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        sa.Column(
            "version",
            sa.Integer(),
            server_default="1",
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),

        sa.CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED', 'CANCELLED')",
            name="ck_approval_requests_status",
        ),
        sa.CheckConstraint(
            "current_step_index >= 0",
            name="ck_approval_requests_step_index",
        ),
        sa.CheckConstraint(
            "version >= 1",
            name="ck_approval_requests_version_positive",
        ),

        sa.ForeignKeyConstraint(
            ["organization_id", "workflow_version_id"],
            ["workflow_versions.organization_id", "workflow_versions.id"],
            name="fk_approval_requests_workflow_version_tenant",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "requester_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_approval_requests_requester_membership",
        ),

        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            name="uq_approval_requests_organization_id",
        ),
    )

    op.create_index(
        "ix_approval_requests_org_status_created",
        "approval_requests",
        ["organization_id", "status", "created_at"],
    )

    op.create_index(
        "ix_approval_requests_org_requester",
        "approval_requests",
        ["organization_id", "requester_user_id"],
    )

    # ----------------------------------------------------------
    # Instantiated approval steps
    # ----------------------------------------------------------

    op.create_table(
        "approval_steps",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("step_index", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("approver_user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "status",
            sa.String(20),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column(
            "condition_result",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),

        sa.CheckConstraint(
            "step_index >= 0",
            name="ck_approval_steps_index",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED', 'SKIPPED')",
            name="ck_approval_steps_status",
        ),

        sa.ForeignKeyConstraint(
            ["organization_id", "request_id"],
            ["approval_requests.organization_id", "approval_requests.id"],
            name="fk_approval_steps_request_tenant",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "approver_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_approval_steps_approver_membership",
        ),

        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            name="uq_approval_steps_organization_id",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            "request_id",
            name="uq_approval_steps_org_id_request",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "request_id",
            "step_index",
            name="uq_approval_steps_request_index",
        ),
    )

    op.create_index(
        "ix_approval_steps_org_request_status",
        "approval_steps",
        ["organization_id", "request_id", "status"],
    )

    op.create_index(
        "ix_approval_steps_org_approver",
        "approval_steps",
        ["organization_id", "approver_user_id", "status"],
    )

    # ----------------------------------------------------------
    # Immutable individual approval decisions
    # ----------------------------------------------------------

    op.create_table(
        "approval_decisions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("step_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=False),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),

        sa.CheckConstraint(
            "decision IN ('APPROVED', 'REJECTED')",
            name="ck_approval_decisions_result",
        ),

        sa.ForeignKeyConstraint(
            ["organization_id", "request_id"],
            ["approval_requests.organization_id", "approval_requests.id"],
            name="fk_approval_decisions_request_tenant",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "step_id", "request_id"],
            [
                "approval_steps.organization_id",
                "approval_steps.id",
                "approval_steps.request_id",
            ],
            name="fk_approval_decisions_step_request_tenant",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_approval_decisions_actor_membership",
        ),

        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "step_id",
            "actor_user_id",
            name="uq_approval_decisions_step_actor",
        ),
    )

    op.create_index(
        "ix_approval_decisions_org_request_created",
        "approval_decisions",
        ["organization_id", "request_id", "created_at"],
    )

    # ----------------------------------------------------------
    # Organization audit events
    # ----------------------------------------------------------

    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("resource_type", sa.String(60), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("outcome", sa.String(20), nullable=False),
        sa.Column("event_metadata", sa.JSON(), nullable=True),
        sa.Column("correlation_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),

        sa.CheckConstraint(
            "outcome IN ('SUCCESS', 'FAILURE')",
            name="ck_audit_events_outcome",
        ),

        # Audit events must not disappear when an organization is removed.
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_audit_events_organization",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_audit_events_actor_membership",
        ),

        sa.PrimaryKeyConstraint("id"),
    )

    op.create_index(
        "ix_audit_events_org_created",
        "audit_events",
        ["organization_id", "created_at"],
    )

    op.create_index(
        "ix_audit_events_org_actor_created",
        "audit_events",
        ["organization_id", "actor_user_id", "created_at"],
    )

    op.create_index(
        "ix_audit_events_org_resource",
        "audit_events",
        ["organization_id", "resource_type", "resource_id"],
    )

    op.create_index(
        "ix_audit_events_org_action_created",
        "audit_events",
        ["organization_id", "action", "created_at"],
    )

    # ----------------------------------------------------------
    # PostgreSQL immutable-record protection
    # ----------------------------------------------------------

    bind = op.get_bind()

    if bind.dialect.name == "postgresql":
        # This trigger function rejects UPDATE and DELETE operations
        # on historical records.
        op.execute(
            """
            CREATE OR REPLACE FUNCTION prevent_immutable_row_mutation()
            RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION
                    'This historical record is immutable: %',
                    TG_TABLE_NAME;
            END;
            $$ LANGUAGE plpgsql;
            """
        )

        for table_name in (
            "workflow_versions",
            "approval_decisions",
            "audit_events",
        ):
            op.execute(
                f"""
                CREATE TRIGGER trg_{table_name}_immutable
                BEFORE UPDATE OR DELETE ON {table_name}
                FOR EACH ROW
                EXECUTE FUNCTION prevent_immutable_row_mutation();
                """
            )


def downgrade() -> None:
    """Remove Stage 5 database objects in reverse dependency order."""

    bind = op.get_bind()

    if bind.dialect.name == "postgresql":
        for table_name in (
            "workflow_versions",
            "approval_decisions",
            "audit_events",
        ):
            op.execute(
                f"DROP TRIGGER IF EXISTS trg_{table_name}_immutable "
                f"ON {table_name};"
            )

        op.execute(
            "DROP FUNCTION IF EXISTS prevent_immutable_row_mutation();"
        )

    # Audit.
    op.drop_index(
        "ix_audit_events_org_action_created",
        table_name="audit_events",
    )
    op.drop_index(
        "ix_audit_events_org_resource",
        table_name="audit_events",
    )
    op.drop_index(
        "ix_audit_events_org_actor_created",
        table_name="audit_events",
    )
    op.drop_index(
        "ix_audit_events_org_created",
        table_name="audit_events",
    )
    op.drop_table("audit_events")

    # Approval decisions.
    op.drop_index(
        "ix_approval_decisions_org_request_created",
        table_name="approval_decisions",
    )
    op.drop_table("approval_decisions")

    # Approval steps.
    op.drop_index(
        "ix_approval_steps_org_approver",
        table_name="approval_steps",
    )
    op.drop_index(
        "ix_approval_steps_org_request_status",
        table_name="approval_steps",
    )
    op.drop_table("approval_steps")

    # Approval requests.
    op.drop_index(
        "ix_approval_requests_org_requester",
        table_name="approval_requests",
    )
    op.drop_index(
        "ix_approval_requests_org_status_created",
        table_name="approval_requests",
    )
    op.drop_table("approval_requests")

    # Workflow versions.
    op.drop_index(
        "ix_workflow_versions_org_workflow",
        table_name="workflow_versions",
    )
    op.drop_table("workflow_versions")

    # Workflow definitions.
    op.drop_index(
        "ix_workflows_org_status",
        table_name="workflows",
    )
    op.drop_table("workflows")
