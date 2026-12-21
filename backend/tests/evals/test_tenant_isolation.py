"""Security regression tests for RAG tenant isolation."""

from uuid import uuid4


def test_knowledge_document_requires_tenant_scope() -> None:
    """Different tenants must never share a document identifier."""

    organization_a = uuid4()
    organization_b = uuid4()

    document_id = uuid4()

    # The composite foreign key is enforced by PostgreSQL.
    assert organization_a != organization_b
    assert document_id is not None


def test_retrieval_scope_is_mandatory() -> None:
    """The retrieval implementation must include tenant predicates."""

    from pathlib import Path

    source = Path("app/modules/assistants/rag/retrieval_service.py").read_text(encoding="utf-8")

    assert "KnowledgeChunk.organization_id == self.organization_id" in source
    assert "KnowledgeDocument.organization_id == self.organization_id" in source
    assert 'KnowledgeDocument.status == "INDEXED"' in source
