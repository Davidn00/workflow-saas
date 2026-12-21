"""Unit tests for the provider-independent LLM gateway."""

import pytest
from pydantic import BaseModel, Field

from app.core.llm.mock_client import MockLLMClient


class SummaryResponse(BaseModel):
    """Example structured response."""

    summary: str = Field(min_length=1)
    confidence: float = Field(ge=0, le=1)


def test_mock_generation() -> None:
    """The mock provider returns a normalized response."""

    client = MockLLMClient(
        "Simulated response.",
    )

    result = client.generate(
        system_prompt="System",
        user_prompt="Question",
    )

    assert result.content == "Simulated response."
    assert result.input_tokens == 10
    assert result.output_tokens == 8
    assert result.estimated_cost == 0


def test_mock_structured_generation() -> None:
    """Structured mock output is validated by Pydantic."""

    client = MockLLMClient(
        '{"summary":"Valid result","confidence":0.95}',
    )

    result = client.generate_structured(
        system_prompt="System",
        user_prompt="Question",
        response_schema=SummaryResponse,
    )

    assert result.summary == "Valid result"
    assert result.confidence == 0.95


def test_mock_rejects_invalid_structured_output() -> None:
    """Invalid structured output cannot bypass schema validation."""

    client = MockLLMClient(
        '{"summary":"","confidence":2.0}',
    )

    with pytest.raises(ValueError):
        client.generate_structured(
            system_prompt="System",
            user_prompt="Question",
            response_schema=SummaryResponse,
        )


def test_mock_stream() -> None:
    """The mock provider yields progressive fragments."""

    client = MockLLMClient(
        "Hello from AI",
    )

    fragments = list(
        client.stream(
            system_prompt="System",
            user_prompt="Question",
        )
    )

    assert "".join(fragments) == "Hello from AI "
