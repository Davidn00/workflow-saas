"""Add customer relationship management and sales pipeline tables.

Revision ID: a3c9e2f71b40
Revises: e55d651e312d
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a3c9e2f71b40"
down_revision: str | Sequence[str] | None = "e55d651e312d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create CRM tables and organization-safe relational constraints."""

    op.create_table(
        "customers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("normalized_name", sa.String(length=200), nullable=False),
        sa.Column("customer_type", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("industry", sa.String(length=100), nullable=True),
        sa.Column("website", sa.String(length=255), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=40), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "customer_type IN ('COMPANY', 'PERSON')", name="ck_customers_type"
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'INACTIVE')", name="ck_customers_status"
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["organizations.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "created_by_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_customers_creator_membership",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "owner_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_customers_owner_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id", "id", name="uq_customers_organization_id"
        ),
    )
    op.create_index(
        "uq_customers_active_normalized_name",
        "customers",
        ["organization_id", "normalized_name"],
        unique=True,
        sqlite_where=sa.text("archived_at IS NULL"),
        postgresql_where=sa.text("archived_at IS NULL"),
    )
    op.create_index(
        "ix_customers_org_status_created",
        "customers",
        ["organization_id", "status", "created_at"],
    )
    op.create_index(
        "ix_customers_org_owner", "customers", ["organization_id", "owner_user_id"]
    )

    op.create_table(
        "contacts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=40), nullable=True),
        sa.Column("job_title", sa.String(length=120), nullable=True),
        sa.Column("is_primary", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            ondelete="CASCADE",
            name="fk_contacts_customer_tenant",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "created_by_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_contacts_creator_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "customer_id", "email", name="uq_contacts_customer_email"
        ),
    )
    op.create_index(
        "ix_contacts_org_customer", "contacts", ["organization_id", "customer_id"]
    )
    op.create_index(
        "uq_contacts_primary_per_customer",
        "contacts",
        ["customer_id"],
        unique=True,
        sqlite_where=sa.text("is_primary = 1"),
        postgresql_where=sa.text("is_primary IS TRUE"),
    )

    op.create_table(
        "customer_notes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
        sa.Column("author_user_id", sa.Uuid(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            ondelete="CASCADE",
            name="fk_customer_notes_customer_tenant",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "author_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_customer_notes_author_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_customer_notes_org_customer_created",
        "customer_notes",
        ["organization_id", "customer_id", "created_at"],
    )

    op.create_table(
        "deals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("customer_id", sa.Uuid(), nullable=False),
        sa.Column("created_by_user_id", sa.Uuid(), nullable=False),
        sa.Column("owner_user_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("stage", sa.String(length=30), nullable=False),
        sa.Column("amount", sa.Numeric(precision=14, scale=2), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("expected_close_date", sa.Date(), nullable=True),
        sa.Column("actual_close_date", sa.Date(), nullable=True),
        sa.Column("lost_reason", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "stage IN ('PROSPECTING', 'QUALIFICATION', 'PROPOSAL', "
            "'NEGOTIATION', 'WON', 'LOST')",
            name="ck_deals_stage",
        ),
        sa.CheckConstraint("amount >= 0", name="ck_deals_amount_nonnegative"),
        sa.CheckConstraint("length(currency) = 3", name="ck_deals_currency_length"),
        sa.ForeignKeyConstraint(
            ["organization_id", "customer_id"],
            ["customers.organization_id", "customers.id"],
            ondelete="RESTRICT",
            name="fk_deals_customer_tenant",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "created_by_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_deals_creator_membership",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "owner_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_deals_owner_membership",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "id", name="uq_deals_organization_id"),
    )
    op.create_index(
        "ix_deals_org_stage_created", "deals", ["organization_id", "stage", "created_at"]
    )
    op.create_index(
        "ix_deals_org_owner", "deals", ["organization_id", "owner_user_id"]
    )
    op.create_index(
        "ix_deals_org_expected_close",
        "deals",
        ["organization_id", "expected_close_date"],
    )


def downgrade() -> None:
    """Drop CRM tables in reverse dependency order."""
    op.drop_index("ix_deals_org_expected_close", table_name="deals")
    op.drop_index("ix_deals_org_owner", table_name="deals")
    op.drop_index("ix_deals_org_stage_created", table_name="deals")
    op.drop_table("deals")

    op.drop_index("ix_customer_notes_org_customer_created", table_name="customer_notes")
    op.drop_table("customer_notes")

    op.drop_index("uq_contacts_primary_per_customer", table_name="contacts")
    op.drop_index("ix_contacts_org_customer", table_name="contacts")
    op.drop_table("contacts")

    op.drop_index("ix_customers_org_owner", table_name="customers")
    op.drop_index("ix_customers_org_status_created", table_name="customers")
    op.drop_index("uq_customers_active_normalized_name", table_name="customers")
    op.drop_table("customers")