"""Citation validation for AI-generated answers."""

import re
from typing import Any

from app.modules.assistants.rag.retrieval_service import RetrievedChunk

CITATION_PATTERN = re.compile(r"\[(S\d+)\]")


def validate_citations(
    answer: str,
    sources: list[RetrievedChunk],
) -> tuple[str, list[dict[str, Any]]]:
    """Remove unsupported citations and return authorized references."""

    allowed = {f"S{index}": source for index, source in enumerate(sources, start=1)}

    found = set(CITATION_PATTERN.findall(answer))

    # Never allow the model to invent a source identifier.
    for reference in found:
        if reference not in allowed:
            answer = answer.replace(
                f"[{reference}]",
                "",
            )

    # Anotación explícita: mypy no puede deducir el tipo de una lista vacía.
    valid_citations: list[dict[str, Any]] = []

    # sorted(): un set no tiene orden, así que las citas salían en orden
    # aleatorio. Ordenadas, la respuesta es determinista.
    for reference in sorted(found):
        source = allowed.get(reference)

        if source is None:
            continue

        valid_citations.append(
            {
                "reference": reference,
                "source_type": source.source_type,
                "source_id": str(source.source_id),
                "title": source.title,
            }
        )

    return answer.strip(), valid_citations
