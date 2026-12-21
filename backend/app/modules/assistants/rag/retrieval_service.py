"""Permission-aware hybrid retrieval for RAG."""

import uuid
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.modules.assistants.models import (
    KnowledgeChunk,
    KnowledgeDocument,
)
from app.modules.assistants.rag.embeddings import EmbeddingService
from app.modules.authorization.models import Permission, RolePermission
from app.modules.organizations.models import Membership

SOURCE_PERMISSIONS = {
    "CUSTOMER": "customer:read",
    "NOTE": "customer:note:read",
    "DEAL": "deal:read",
    "TASK": "task:read",
    "COMMENT": "task:comment:read",
    "FILE": "document:read",
}


@dataclass(frozen=True)
class RetrievedChunk:
    """Authorized retrieval result with citation metadata."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    source_type: str
    source_id: uuid.UUID
    title: str
    content: str
    score: float


@dataclass
class _FusedCandidate:
    """Intermediate candidate while merging vector and text rankings."""

    chunk: KnowledgeChunk
    document: KnowledgeDocument
    score: float


class HybridRetrievalService:
    """Retrieve only sources visible to the authenticated membership."""

    def __init__(
        self,
        db: Session,
        organization_id: uuid.UUID,
        user_id: uuid.UUID,
        membership: Membership,
        embeddings: EmbeddingService | None = None,
    ) -> None:
        self.db = db
        self.organization_id = organization_id
        self.user_id = user_id
        self.membership = membership
        self.embeddings = embeddings or EmbeddingService()
        self.settings = get_settings()

    def _allowed_source_types(self) -> set[str]:
        """Resolve source visibility from the role permission catalog."""

        permission_codes = {permission_code for permission_code in SOURCE_PERMISSIONS.values()}

        rows = (
            self.db.execute(
                select(Permission.code)
                .join(
                    RolePermission,
                    RolePermission.permission_id == Permission.id,
                )
                .where(
                    RolePermission.role_id == self.membership.role_id,
                    Permission.code.in_(permission_codes),
                )
            )
            .scalars()
            .all()
        )

        granted = set(rows)

        return {
            source_type
            for source_type, permission_code in SOURCE_PERMISSIONS.items()
            if permission_code in granted
        }

    def retrieve(self, question: str) -> list[RetrievedChunk]:
        """Execute permission-filtered hybrid retrieval."""

        question = question.strip()

        if not question:
            raise ApplicationError("validation_error", 422)

        allowed_types = self._allowed_source_types()

        if not allowed_types:
            return []

        query_embedding = self.embeddings.embed([question])[0]

        base_filters = (
            KnowledgeChunk.organization_id == self.organization_id,
            KnowledgeDocument.organization_id == self.organization_id,
            KnowledgeDocument.status == "INDEXED",
            KnowledgeChunk.source_version == KnowledgeDocument.source_version,
            KnowledgeDocument.source_type.in_(allowed_types),
        )

        # Vector search: tenant and permission predicates are applied
        # before ranking and limiting candidates.
        vector_distance = KnowledgeChunk.embedding.cosine_distance(query_embedding)

        vector_statement = (
            select(
                KnowledgeChunk,
                KnowledgeDocument,
                vector_distance.label("distance"),
            )
            .join(
                KnowledgeDocument,
                KnowledgeDocument.id == KnowledgeChunk.document_id,
            )
            .where(*base_filters)
            .order_by(vector_distance.asc())
            .limit(self.settings.ai_vector_candidates)
        )

        vector_rows = self.db.execute(vector_statement).all()

        # Text search is independently filtered by the same tenant
        # and source permission restrictions.
        text_rank = func.ts_rank_cd(
            func.to_tsvector("simple", KnowledgeChunk.content),
            func.plainto_tsquery("simple", question),
        )

        text_statement = (
            select(
                KnowledgeChunk,
                KnowledgeDocument,
                text_rank.label("rank"),
            )
            .join(
                KnowledgeDocument,
                KnowledgeDocument.id == KnowledgeChunk.document_id,
            )
            .where(
                *base_filters,
                func.to_tsvector(
                    "simple",
                    KnowledgeChunk.content,
                ).op("@@")(func.plainto_tsquery("simple", question)),
            )
            .order_by(text_rank.desc())
            .limit(self.settings.ai_text_candidates)
        )

        text_rows = self.db.execute(text_statement).all()

        # Reciprocal Rank Fusion combines the two independent rankings.
        # It avoids comparing raw cosine distances with text rank values.
        fused: dict[uuid.UUID, _FusedCandidate] = {}
        rrf_constant = 60

        for rank, row in enumerate(vector_rows, start=1):
            # "_" descarta la distancia: el orden ya viene en "rank".
            chunk, document, _ = row

            fused[chunk.id] = _FusedCandidate(
                chunk=chunk,
                document=document,
                score=1 / (rrf_constant + rank),
            )

        for rank, row in enumerate(text_rows, start=1):
            chunk, document, _ = row

            existing = fused.get(chunk.id)

            if existing is not None:
                # El chunk apareció en ambos rankings: se suman los aportes.
                existing.score += 1 / (rrf_constant + rank)
            else:
                fused[chunk.id] = _FusedCandidate(
                    chunk=chunk,
                    document=document,
                    score=1 / (rrf_constant + rank),
                )

        results = sorted(
            fused.values(),
            key=lambda candidate: candidate.score,
            reverse=True,
        )

        # A final source-version check prevents stale chunks from
        # entering the generation context.
        retrieved: list[RetrievedChunk] = []

        for candidate in results:
            if candidate.chunk.source_version != candidate.document.source_version:
                continue

            retrieved.append(
                RetrievedChunk(
                    chunk_id=candidate.chunk.id,
                    document_id=candidate.document.id,
                    source_type=candidate.document.source_type,
                    source_id=candidate.document.source_id,
                    title=candidate.document.title,
                    content=candidate.chunk.content,
                    score=candidate.score,
                )
            )

            if len(retrieved) >= self.settings.ai_max_retrieval_results:
                break

        return retrieved
