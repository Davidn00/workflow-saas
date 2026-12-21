"""LLM provider factory."""

from functools import lru_cache

from app.core.config import get_settings
from app.core.llm.base import LLMClient
from app.core.llm.mock_client import MockLLMClient
from app.core.llm.ollama_client import OllamaLLMClient


@lru_cache
def get_llm_client() -> LLMClient:
    """Return the configured LLM provider."""

    settings = get_settings()

    if settings.ai_provider == "mock":
        return MockLLMClient()

    if settings.ai_provider == "ollama":
        return OllamaLLMClient()

    raise ValueError("Unsupported AI provider.")
