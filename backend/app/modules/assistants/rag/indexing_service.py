"""Transactional knowledge indexing and reindexing."""

import hashlib
import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.assistants.models import (
    KnowledgeChunk,
    KnowledgeDocument,
)
from app.modules.assistants.rag.chunking import chunk_text
from app.modules.assistants.rag.embeddings import EmbeddingService
from app.modules.assistants.rag.source_registry import (
    KnowledgeSourceRegistry,
)


class KnowledgeIndexingService:
    """Index organization-owned business resources."""

    def __init__(
        self,
        db: Session,
        embeddings: EmbeddingService | None = None,
    ) -> None:
        self.db = db
        self.settings = get_settings()
        self.embeddings = embeddings or EmbeddingService()

    def index_source(
        self,
        *,
        organization_id: uuid.UUID,
        source_type: str,
        source_id: uuid.UUID,
    ) -> bool:
        """Index a source idempotently."""

        registry = KnowledgeSourceRegistry(
            self.db,
            organization_id,
        )

        source = registry.load(
            source_type=source_type,
            source_id=source_id,
        )

        document = self.db.scalar(
            select(KnowledgeDocument)
            .where(
                KnowledgeDocument.organization_id == organization_id,
                KnowledgeDocument.source_type == source_type,
                KnowledgeDocument.source_id == source_id,
            )
            .with_for_update()
        )

        if source is None:
            if document is not None:
                document.status = "DELETED"

                self.db.execute(
                    delete(KnowledgeChunk).where(
                        KnowledgeChunk.organization_id == organization_id,
                        KnowledgeChunk.document_id == document.id,
                    )
                )

            self.db.flush()
            return False

        content = source.content[: self.settings.ai_max_indexed_document_characters]

        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

        if (
            document is not None
            and document.content_hash == content_hash
            and document.source_version == source.source_version
            and document.status == "INDEXED"
        ):
            return False

        if document is None:
            document = KnowledgeDocument(
                organization_id=organization_id,
                source_type=source_type,
                source_id=source_id,
                source_version=source.source_version,
                title=source.title,
                content_hash=content_hash,
                status="PENDING",
                metadata_json={},
            )

            self.db.add(document)
            self.db.flush()

        # Existing chunks are replaced in the same transaction.
        self.db.execute(
            delete(KnowledgeChunk).where(
                KnowledgeChunk.organization_id == organization_id,
                KnowledgeChunk.document_id == document.id,
            )
        )

        chunks = chunk_text(
            content,
            chunk_size=self.settings.ai_chunk_size,
            overlap=self.settings.ai_chunk_overlap,
        )

        if not chunks:
            document.status = "INDEXED"
            document.last_indexed_at = datetime.now(UTC)
            self.db.flush()
            return True

        embeddings = self.embeddings.embed(chunks)

        for position, (chunk, embedding) in enumerate(zip(chunks, embeddings, strict=True)):
            self.db.add(
                KnowledgeChunk(
                    organization_id=organization_id,
                    document_id=document.id,
                    chunk_index=position,
                    content=chunk,
                    embedding=embedding,
                    source_version=source.source_version,
                )
            )

        document.source_version = source.source_version
        document.content_hash = content_hash
        document.title = source.title
        document.status = "INDEXED"
        document.last_indexed_at = datetime.now(UTC)

        self.db.flush()

        return True
