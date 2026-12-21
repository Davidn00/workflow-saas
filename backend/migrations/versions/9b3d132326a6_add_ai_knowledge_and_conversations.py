"""add AI knowledge and conversations

Revision ID: 9b3d132326a6
Revises: 4ed93490ceeb
Create Date: 2026-12-19 16:22:29.707457

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision: str = '9b3d132326a6'
down_revision: Union[str, Sequence[str], None] = '4ed93490ceeb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """Create vector extension and AI knowledge tables."""

    # PostgreSQL must have the pgvector extension installed.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "knowledge_documents",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("source_type", sa.String(30), nullable=False),
        sa.Column("source_id", sa.Uuid(), nullable=False),
        sa.Column("source_version", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("status", sa.String(20), server_default="PENDING", nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("last_indexed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            ondelete="CASCADE",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "source_type",
            "source_id",
            name="uq_knowledge_document_source",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            name="uq_knowledge_document_tenant_id",
        ),
        sa.CheckConstraint(
            "source_type IN "
            "('CUSTOMER', 'NOTE', 'DEAL', 'TASK', 'COMMENT', 'FILE')",
            name="ck_knowledge_document_source_type",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'INDEXED', 'FAILED', 'DELETED')",
            name="ck_knowledge_document_status",
        ),
        sa.CheckConstraint(
            "source_version >= 1",
            name="ck_knowledge_document_version",
        ),
    )

    op.create_index(
        "ix_knowledge_documents_org_status",
        "knowledge_documents",
        ["organization_id", "status"],
    )

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(768), nullable=False),
        sa.Column("source_version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "document_id"],
            ["knowledge_documents.organization_id", "knowledge_documents.id"],
            ondelete="CASCADE",
            name="fk_knowledge_chunk_document_tenant",
        ),
        sa.UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_knowledge_chunk_position",
        ),
        sa.CheckConstraint(
            "chunk_index >= 0",
            name="ck_knowledge_chunk_index",
        ),
    )

    op.create_index(
        "ix_knowledge_chunks_org_document",
        "knowledge_chunks",
        ["organization_id", "document_id"],
    )

    op.create_table(
        "ai_conversations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("assistant_type", sa.String(40), nullable=False),
        sa.Column("locale", sa.String(5), nullable=False),
        sa.Column("title", sa.String(150), nullable=False),
        sa.Column("status", sa.String(20), server_default="ACTIVE", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["organization_id", "user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_ai_conversation_membership",
        ),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            name="uq_ai_conversation_tenant_id",
        ),
        sa.CheckConstraint(
            "locale IN ('es', 'en')",
            name="ck_ai_conversation_locale",
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'ARCHIVED', 'DELETED')",
            name="ck_ai_conversation_status",
        ),
    )

    op.create_index(
        "ix_ai_conversations_org_user_updated",
        "ai_conversations",
        ["organization_id", "user_id", "updated_at"],
    )

    op.create_table(
        "ai_messages",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("citations", sa.JSON(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["organization_id", "conversation_id"],
            ["ai_conversations.organization_id", "ai_conversations.id"],
            ondelete="CASCADE",
            name="fk_ai_message_conversation_tenant",
        ),
        sa.CheckConstraint(
            "role IN ('USER', 'ASSISTANT', 'SYSTEM')",
            name="ck_ai_message_role",
        ),
    )

    op.create_index(
        "ix_ai_messages_org_conversation_created",
        "ai_messages",
        ["organization_id", "conversation_id", "created_at"],
    )


def downgrade() -> None:
    """Remove AI conversation and RAG tables."""

    op.drop_index(
        "ix_ai_messages_org_conversation_created",
        table_name="ai_messages",
    )
    op.drop_table("ai_messages")

    op.drop_index(
        "ix_ai_conversations_org_user_updated",
        table_name="ai_conversations",
    )
    op.drop_table("ai_conversations")

    op.drop_index(
        "ix_knowledge_chunks_org_document",
        table_name="knowledge_chunks",
    )
    op.drop_table("knowledge_chunks")

    op.drop_index(
        "ix_knowledge_documents_org_status",
        table_name="knowledge_documents",
    )
    op.drop_table("knowledge_documents")

    # Keep the vector extension: other application components may use it.
