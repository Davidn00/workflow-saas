"""add AI usage and organization quotas

Revision ID: 4ed93490ceeb
Revises: fe59d48e011a
Create Date: 2026-12-19 13:06:11.428060

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '4ed93490ceeb'
down_revision: Union[str, Sequence[str], None] = 'fe59d48e011a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create AI usage and organization quota tables."""

    op.create_table(
        "ai_organization_quotas",
        sa.Column(
            "organization_id",
            sa.Uuid(),
            nullable=False,
        ),
        sa.Column(
            "enabled",
            sa.Boolean(),
            server_default=sa.true(),
            nullable=False,
        ),
        sa.Column(
            "monthly_token_limit",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "monthly_request_limit",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.CheckConstraint(
            "monthly_token_limit >= 0",
            name="ck_ai_quota_tokens_nonnegative",
        ),
        sa.CheckConstraint(
            "monthly_request_limit >= 0",
            name="ck_ai_quota_requests_nonnegative",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("organization_id"),
    )

    op.create_table(
        "ai_usage_logs",
        sa.Column(
            "id",
            sa.Uuid(),
            nullable=False,
        ),
        sa.Column(
            "organization_id",
            sa.Uuid(),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            sa.Uuid(),
            nullable=True,
        ),
        sa.Column(
            "request_id",
            sa.Uuid(),
            nullable=False,
        ),
        sa.Column(
            "assistant_type",
            sa.String(length=40),
            nullable=False,
        ),
        sa.Column(
            "provider",
            sa.String(length=40),
            nullable=False,
        ),
        sa.Column(
            "model",
            sa.String(length=120),
            nullable=False,
        ),
        sa.Column(
            "prompt_version",
            sa.String(length=30),
            nullable=False,
        ),
        sa.Column(
            "input_tokens",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "output_tokens",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "latency_ms",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "estimated_cost",
            sa.Float(),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            nullable=False,
        ),
        sa.Column(
            "error_code",
            sa.String(length=80),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
        ),
        sa.CheckConstraint(
            "input_tokens >= 0 AND output_tokens >= 0",
            name="ck_ai_usage_tokens_nonnegative",
        ),
        sa.CheckConstraint(
            "latency_ms >= 0",
            name="ck_ai_usage_latency_nonnegative",
        ),
        sa.CheckConstraint(
            "estimated_cost >= 0",
            name="ck_ai_usage_cost_nonnegative",
        ),
        sa.CheckConstraint(
            "status IN ('SUCCESS', 'FAILURE', 'CANCELLED')",
            name="ck_ai_usage_status",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_ai_usage_actor_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_id"),
    )

    op.create_index(
        "ix_ai_usage_org_created",
        "ai_usage_logs",
        ["organization_id", "created_at"],
    )

    op.create_index(
        "ix_ai_usage_org_actor_created",
        "ai_usage_logs",
        ["organization_id", "actor_user_id", "created_at"],
    )

    op.create_index(
        "ix_ai_usage_org_assistant_created",
        "ai_usage_logs",
        ["organization_id", "assistant_type", "created_at"],
    )


def downgrade() -> None:
    """Remove AI telemetry and quota tables."""

    op.drop_index(
        "ix_ai_usage_org_assistant_created",
        table_name="ai_usage_logs",
    )

    op.drop_index(
        "ix_ai_usage_org_actor_created",
        table_name="ai_usage_logs",
    )

    op.drop_index(
        "ix_ai_usage_org_created",
        table_name="ai_usage_logs",
    )

    op.drop_table("ai_usage_logs")
    op.drop_table("ai_organization_quotas")
