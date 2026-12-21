"""Deterministic mock provider for automated tests."""

from collections.abc import Iterator
from typing import TypeVar

from pydantic import BaseModel

from app.core.llm.base import LLMResult

T = TypeVar("T", bound=BaseModel)


class MockLLMClient:
    """Provide deterministic responses without external inference."""

    def __init__(
        self,
        response: str = "This is a simulated AI response.",
    ) -> None:
        self.response = response

    def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        max_tokens: int = 1000,
        temperature: float = 0.2,
    ) -> LLMResult:
        """Return a deterministic response."""

        return LLMResult(
            content=self.response,
            input_tokens=10,
            output_tokens=8,
            model=model or "mock-model",
            finish_reason="stop",
            estimated_cost=0.0,
        )

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[T],
        model: str | None = None,
        max_tokens: int = 1000,
    ) -> T:
        """Validate deterministic JSON using the requested schema."""

        try:
            return response_schema.model_validate_json(self.response)

        except Exception:
            raise ValueError("Mock response does not match the requested schema.") from None

    def stream(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        max_tokens: int = 1000,
    ) -> Iterator[str]:
        """Yield deterministic fragments."""

        words = self.response.split(" ")

        for word in words:
            yield f"{word} "
