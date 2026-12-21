"""AI knowledge, conversation and usage persistence models."""

import uuid
from datetime import UTC, datetime
from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class KnowledgeDocument(Base):
    """A versioned organization-owned knowledge source."""

    __tablename__ = "knowledge_documents"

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

    # Identifies the source type: CUSTOMER, NOTE, TASK, COMMENT or FILE.
    source_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    # The indexing version prevents stale worker jobs from overwriting
    # a newer version of the same source.
    source_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
    )

    content_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    # Metadata must never contain secrets or unrestricted source content.
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )

    last_indexed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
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

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "source_type",
            "source_id",
            name="uq_knowledge_document_source",
        ),
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_knowledge_document_tenant_id",
        ),
        CheckConstraint(
            "source_type IN ('CUSTOMER', 'NOTE', 'DEAL', 'TASK', 'COMMENT', 'FILE')",
            name="ck_knowledge_document_source_type",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'INDEXED', 'FAILED', 'DELETED')",
            name="ck_knowledge_document_status",
        ),
        CheckConstraint(
            "source_version >= 1",
            name="ck_knowledge_document_version",
        ),
        Index(
            "ix_knowledge_documents_org_status",
            "organization_id",
            "status",
        ),
    )


class KnowledgeChunk(Base):
    """A searchable fragment of an authorized source document."""

    __tablename__ = "knowledge_chunks"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    document_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    # 768 dimensions correspond to nomic-embed-text.
    embedding: Mapped[list[float]] = mapped_column(
        Vector(768),
        nullable=False,
    )

    # Store the source version so stale chunks can be rejected.
    source_version: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "document_id"],
            [
                "knowledge_documents.organization_id",
                "knowledge_documents.id",
            ],
            ondelete="CASCADE",
            name="fk_knowledge_chunk_document_tenant",
        ),
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_knowledge_chunk_position",
        ),
        CheckConstraint(
            "chunk_index >= 0",
            name="ck_knowledge_chunk_index",
        ),
        Index(
            "ix_knowledge_chunks_org_document",
            "organization_id",
            "document_id",
        ),
        # NUEVO: índice vectorial HNSW para búsqueda por similitud coseno.
        # Debe coincidir con el creado en la migración 12e32fbe83a5:
        # - postgresql_using="hnsw": tipo de índice de pgvector.
        # - postgresql_ops: operador de distancia (vector_cosine_ops <=> coseno).
        Index(
            "ix_knowledge_chunks_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )


class AIConversation(Base):
    """An AI conversation owned by one organization and one user."""

    __tablename__ = "ai_conversations"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    assistant_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    locale: Mapped[str] = mapped_column(
        String(5),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="ACTIVE",
        server_default="ACTIVE",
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

    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_ai_conversation_membership",
        ),
        UniqueConstraint(
            "organization_id",
            "id",
            name="uq_ai_conversation_tenant_id",
        ),
        CheckConstraint(
            "locale IN ('es', 'en')",
            name="ck_ai_conversation_locale",
        ),
        CheckConstraint(
            "status IN ('ACTIVE', 'ARCHIVED', 'DELETED')",
            name="ck_ai_conversation_status",
        ),
        Index(
            "ix_ai_conversations_org_user_updated",
            "organization_id",
            "user_id",
            "updated_at",
        ),
    )


class AIMessage(Base):
    """Persisted conversational message with verified citations."""

    __tablename__ = "ai_messages"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    citations: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    # Model metadata is useful for diagnostics; secrets are forbidden.
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "conversation_id"],
            [
                "ai_conversations.organization_id",
                "ai_conversations.id",
            ],
            ondelete="CASCADE",
            name="fk_ai_message_conversation_tenant",
        ),
        CheckConstraint(
            "role IN ('USER', 'ASSISTANT', 'SYSTEM')",
            name="ck_ai_message_role",
        ),
        Index(
            "ix_ai_messages_org_conversation_created",
            "organization_id",
            "conversation_id",
            "created_at",
        ),
    )


class AIActionProposal(Base):
    """A human-confirmed proposal for a business write operation."""

    __tablename__ = "ai_action_proposals"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    assistant_type: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
    )

    action_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    # Only validated, normalized business arguments are stored.
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
    )

    idempotency_key: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    executed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    result_resource_id: Mapped[uuid.UUID | None] = mapped_column(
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
            ["organization_id", "conversation_id"],
            [
                "ai_conversations.organization_id",
                "ai_conversations.id",
            ],
            name="fk_ai_proposal_conversation_tenant",
        ),
        ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_ai_proposal_actor_membership",
        ),
        UniqueConstraint(
            "organization_id",
            "idempotency_key",
            name="uq_ai_proposal_idempotency",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'CONFIRMED', 'EXECUTED', 'REJECTED', 'EXPIRED', 'FAILED')",
            name="ck_ai_proposal_status",
        ),
        Index(
            "ix_ai_proposals_org_actor_status",
            "organization_id",
            "actor_user_id",
            "status",
        ),
    )


class AIOrganizationQuota(Base):
    """Monthly AI consumption limits for one organization."""

    __tablename__ = "ai_organization_quotas"

    # La PK es la propia organización: una única cuota por organización.
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        primary_key=True,
    )

    # server_default coincide con la migración (sa.true()).
    enabled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    monthly_token_limit: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    monthly_request_limit: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )

    __table_args__ = (
        CheckConstraint(
            "monthly_token_limit >= 0",
            name="ck_ai_quota_tokens_nonnegative",
        ),
        CheckConstraint(
            "monthly_request_limit >= 0",
            name="ck_ai_quota_requests_nonnegative",
        ),
    )


class AIUsageLog(Base):
    """Append-only record of every AI request, for billing and audit."""

    __tablename__ = "ai_usage_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    # ondelete="RESTRICT" coincide con la migración: no se puede borrar una
    # organización que tenga historial de uso.
    organization_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("organizations.id", ondelete="RESTRICT"),
        nullable=False,
    )

    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        nullable=True,
    )

    # Único: garantiza idempotencia (una petición = una fila de uso).
    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
        unique=True,
    )

    assistant_type: Mapped[str] = mapped_column(String(40), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(30), nullable=False)

    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False)

    estimated_cost: Mapped[float] = mapped_column(Float, nullable=False)

    status: Mapped[str] = mapped_column(String(20), nullable=False)

    error_code: Mapped[str | None] = mapped_column(
        String(80),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    __table_args__ = (
        # FK compuesta: el actor debe ser miembro de esa organización.
        ForeignKeyConstraint(
            ["organization_id", "actor_user_id"],
            ["memberships.organization_id", "memberships.user_id"],
            name="fk_ai_usage_actor_membership",
        ),
        CheckConstraint(
            "input_tokens >= 0 AND output_tokens >= 0",
            name="ck_ai_usage_tokens_nonnegative",
        ),
        CheckConstraint(
            "latency_ms >= 0",
            name="ck_ai_usage_latency_nonnegative",
        ),
        CheckConstraint(
            "estimated_cost >= 0",
            name="ck_ai_usage_cost_nonnegative",
        ),
        CheckConstraint(
            "status IN ('SUCCESS', 'FAILURE', 'CANCELLED')",
            name="ck_ai_usage_status",
        ),
        Index(
            "ix_ai_usage_org_created",
            "organization_id",
            "created_at",
        ),
        Index(
            "ix_ai_usage_org_actor_created",
            "organization_id",
            "actor_user_id",
            "created_at",
        ),
        Index(
            "ix_ai_usage_org_assistant_created",
            "organization_id",
            "assistant_type",
            "created_at",
        ),
    )
