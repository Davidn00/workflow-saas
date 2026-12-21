"""Provider-independent LLM contracts."""

from collections.abc import Iterator
from typing import Protocol, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMResult(BaseModel):
    """Normalized response returned by an LLM provider."""

    content: str

    input_tokens: int = 0
    output_tokens: int = 0

    model: str
    finish_reason: str | None = None

    # Local Ollama inference does not report monetary API charges.
    estimated_cost: float = 0.0


class LLMClient(Protocol):
    """Common interface implemented by all LLM providers."""

    def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        max_tokens: int = 1000,
        temperature: float = 0.2,
    ) -> LLMResult:
        """Generate a normalized response."""

    def generate_structured(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[T],
        model: str | None = None,
        max_tokens: int = 1000,
    ) -> T:
        """Generate a response validated against a Pydantic schema."""

    def stream(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        max_tokens: int = 1000,
    ) -> Iterator[str]:
        """Yield generated text fragments."""
