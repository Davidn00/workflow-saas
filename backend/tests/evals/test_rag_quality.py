"""Deterministic tests for RAG preprocessing."""

from app.modules.assistants.rag.chunking import chunk_text


def test_empty_content_returns_no_chunks() -> None:
    assert chunk_text("") == []


def test_short_content_returns_one_chunk() -> None:
    result = chunk_text(
        "A short business description.",
        chunk_size=100,
        overlap=10,
    )

    assert len(result) == 1
    assert result[0] == "A short business description."


def test_long_content_creates_overlapping_chunks() -> None:
    content = " ".join(f"sentence-{index}." for index in range(500))

    chunks = chunk_text(
        content,
        chunk_size=200,
        overlap=30,
    )

    assert len(chunks) > 1
    assert all(chunks)
    assert all(len(chunk) <= 200 for chunk in chunks)


def test_invalid_overlap_is_rejected() -> None:
    import pytest

    with pytest.raises(ValueError):
        chunk_text(
            "Example content.",
            chunk_size=100,
            overlap=100,
        )
