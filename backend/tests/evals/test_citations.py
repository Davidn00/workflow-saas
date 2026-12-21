"""Tests for citation integrity."""

import uuid

from app.modules.assistants.rag.citation_service import (
    validate_citations,
)
from app.modules.assistants.rag.retrieval_service import (
    RetrievedChunk,
)


def test_valid_citation_is_preserved() -> None:
    source = RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        source_type="DEAL",
        source_id=uuid.uuid4(),
        title="ERP Opportunity",
        content="The opportunity is in negotiation.",
        score=0.03,
    )

    answer, citations = validate_citations(
        "The opportunity is in negotiation [S1].",
        [source],
    )

    assert "[S1]" in answer
    assert len(citations) == 1
    assert citations[0]["source_type"] == "DEAL"


def test_unknown_citation_is_removed() -> None:
    answer, citations = validate_citations(
        "Information [S99].",
        [],
    )

    assert "[S99]" not in answer
    assert citations == []


def test_multiple_unknown_citations_are_removed() -> None:
    answer, citations = validate_citations(
        "Information [S1] and [S2].",
        [],
    )

    assert "[S1]" not in answer
    assert "[S2]" not in answer
    assert citations == []
