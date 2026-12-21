"""Ollama-based embedding generation."""

import httpx

from app.core.config import get_settings


class EmbeddingService:
    """Generate normalized embeddings through the local Ollama API."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate one embedding for every supplied text."""

        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError("Embedding input cannot be empty.")

        payload = {
            "model": self.settings.ai_embedding_model,
            "input": texts,
        }

        timeout = httpx.Timeout(
            connect=self.settings.ai_connect_timeout_seconds,
            read=self.settings.ai_read_timeout_seconds,
            write=self.settings.ai_read_timeout_seconds,
            pool=self.settings.ai_connect_timeout_seconds,
        )

        try:
            with httpx.Client(
                timeout=timeout,
                follow_redirects=False,
            ) as client:
                response = client.post(
                    f"{self.settings.ai_ollama_base_url.rstrip('/')}/api/embed",
                    json=payload,
                )

                response.raise_for_status()
                data = response.json()

        except httpx.HTTPError:
            raise RuntimeError("Embedding provider is unavailable.") from None

        embeddings = data.get("embeddings")

        if not isinstance(embeddings, list):
            raise RuntimeError("Invalid embedding provider response.")

        if len(embeddings) != len(texts):
            raise RuntimeError("Embedding response count mismatch.")

        result: list[list[float]] = []

        for embedding in embeddings:
            if not isinstance(embedding, list):
                raise RuntimeError("Invalid embedding vector.")

            if len(embedding) != self.settings.ai_embedding_dimensions:
                raise RuntimeError("Embedding dimension mismatch.")

            if not all(isinstance(x, (int, float)) for x in embedding):
                raise RuntimeError("Invalid embedding values.")

            result.append([float(x) for x in embedding])

        return result
