"""add AI knowledge conversations and proposals

Revision ID: 12e32fbe83a5
Revises: 9b3d132326a6
Create Date: 2026-12-21 11:31:06.135134

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '12e32fbe83a5'
down_revision: Union[str, Sequence[str], None] = '9b3d132326a6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create AI action proposals and align JSON columns with the ORM (JSONB)."""

    # 1) Nueva tabla: propuestas de acciones generadas por IA.
    #    Depende de ai_conversations (FK compuesta) y memberships, que ya existen.
    op.create_table(
        "ai_action_proposals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=False),
        sa.Column("assistant_type", sa.String(length=40), nullable=False),
        sa.Column("action_type", sa.String(length=50), nullable=False),
        # JSONB (no JSON): coincide con el tipo declarado en el modelo.
        sa.Column(
            "payload",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("idempotency_key", sa.String(length=100), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("result_resource_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN "
            "('PENDING', 'CONFIRMED', 'EXECUTED', 'REJECTED', 'EXPIRED', 'FAILED')",
            name="ck_ai_proposal_status",
        ),
        # El actor debe ser miembro de la organización.
        sa.ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_ai_proposal_actor_membership",
        ),
        # La conversación debe pertenecer a la misma organización.
        sa.ForeignKeyConstraint(
            ["organization_id", "conversation_id"],
            ["ai_conversations.organization_id", "ai_conversations.id"],
            name="fk_ai_proposal_conversation_tenant",
        ),
        sa.PrimaryKeyConstraint("id"),
        # Evita ejecutar dos veces la misma propuesta (idempotencia).
        sa.UniqueConstraint(
            "organization_id",
            "idempotency_key",
            name="uq_ai_proposal_idempotency",
        ),
    )

    op.create_index(
        "ix_ai_proposals_org_actor_status",
        "ai_action_proposals",
        ["organization_id", "actor_user_id", "status"],
        unique=False,
    )

    # 2) La migración 9b3d132326a6 creó estas columnas como JSON, pero los
    #    modelos usan JSONB. postgresql_using hace explícita la conversión
    #    de los datos existentes.
    op.alter_column(
        "ai_messages",
        "citations",
        existing_type=postgresql.JSON(astext_type=sa.Text()),
        type_=postgresql.JSONB(astext_type=sa.Text()),
        existing_nullable=False,
        postgresql_using="citations::jsonb",
    )
    op.alter_column(
        "ai_messages",
        "metadata_json",
        existing_type=postgresql.JSON(astext_type=sa.Text()),
        type_=postgresql.JSONB(astext_type=sa.Text()),
        existing_nullable=False,
        postgresql_using="metadata_json::jsonb",
    )
    op.alter_column(
        "knowledge_documents",
        "metadata_json",
        existing_type=postgresql.JSON(astext_type=sa.Text()),
        type_=postgresql.JSONB(astext_type=sa.Text()),
        existing_nullable=False,
        postgresql_using="metadata_json::jsonb",
    )

    # 3) Índice HNSW para búsqueda por similitud coseno sobre los embeddings.
    #    Alembic no lo autogenera porque el modelo no lo declara. Requiere
    #    pgvector >= 0.5 (la imagen pgvector/pgvector:pg16 lo cumple).
    #    vector_cosine_ops debe coincidir con el operador de tus consultas (<=>).
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_knowledge_chunks_embedding_hnsw "
        "ON knowledge_chunks USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    """Revert: drop HNSW index, restore JSON columns, drop proposals."""

    # Orden inverso al de upgrade().
    op.execute("DROP INDEX IF EXISTS ix_knowledge_chunks_embedding_hnsw")

    op.alter_column(
        "knowledge_documents",
        "metadata_json",
        existing_type=postgresql.JSONB(astext_type=sa.Text()),
        type_=postgresql.JSON(astext_type=sa.Text()),
        existing_nullable=False,
        postgresql_using="metadata_json::json",
    )
    op.alter_column(
        "ai_messages",
        "metadata_json",
        existing_type=postgresql.JSONB(astext_type=sa.Text()),
        type_=postgresql.JSON(astext_type=sa.Text()),
        existing_nullable=False,
        postgresql_using="metadata_json::json",
    )
    op.alter_column(
        "ai_messages",
        "citations",
        existing_type=postgresql.JSONB(astext_type=sa.Text()),
        type_=postgresql.JSON(astext_type=sa.Text()),
        existing_nullable=False,
        postgresql_using="citations::json",
    )

    op.drop_index(
        "ix_ai_proposals_org_actor_status",
        table_name="ai_action_proposals",
    )
    op.drop_table("ai_action_proposals")