"""Deterministic text chunking for knowledge indexing."""

import re


def normalize_text(value: str) -> str:
    """Normalize whitespace without changing the source meaning."""

    value = value.replace("\x00", "")
    value = re.sub(r"\r\n?", "\n", value)
    value = re.sub(r"[ \t]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value)

    return value.strip()


def chunk_text(
    content: str,
    *,
    chunk_size: int = 1200,
    overlap: int = 180,
) -> list[str]:
    """Split content into overlapping chunks while preferring boundaries."""

    if chunk_size < 1:
        raise ValueError("Chunk size must be positive.")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk overlap.")

    normalized = normalize_text(content)

    if not normalized:
        return []

    if len(normalized) <= chunk_size:
        return [normalized]

    chunks: list[str] = []
    start = 0

    while start < len(normalized):
        end = min(start + chunk_size, len(normalized))

        # Prefer paragraph, sentence or word boundaries.
        if end < len(normalized):
            boundary = normalized.rfind("\n", start, end)

            if boundary < start + chunk_size // 2:
                boundary = normalized.rfind(". ", start, end)

            if boundary < start + chunk_size // 2:
                boundary = normalized.rfind(" ", start, end)

            if boundary > start:
                end = boundary + 1

        piece = normalized[start:end].strip()

        if piece:
            chunks.append(piece)

        if end >= len(normalized):
            break

        next_start = max(end - overlap, start + 1)

        # Prevent an infinite loop on pathological input.
        if next_start <= start:
            raise RuntimeError("Text chunking did not advance.")

        start = next_start

    return chunks
