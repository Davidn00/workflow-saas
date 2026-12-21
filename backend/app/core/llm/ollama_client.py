"""Local Ollama provider implementation."""

import json
import random
import time
from collections.abc import Iterator
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings
from app.core.llm.base import LLMResult

T = TypeVar("T", bound=BaseModel)


class LLMProviderError(Exception):
    """Normalized provider failure without leaking internal details."""


class OllamaLLMClient:
    """Communicate with a local Ollama inference server."""

    def __init__(self) -> None:
        self.settings = get_settings()

        self.base_url = self.settings.ai_ollama_base_url.rstrip("/")

        self.timeout = httpx.Timeout(
            connect=self.settings.ai_connect_timeout_seconds,
            read=self.settings.ai_read_timeout_seconds,
            write=self.settings.ai_read_timeout_seconds,
            pool=self.settings.ai_connect_timeout_seconds,
        )

    def _request(
        self,
        *,
        endpoint: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a bounded request with exponential backoff."""

        last_error: Exception | None = None

        for attempt in range(self.settings.ai_max_retries + 1):
            try:
                with httpx.Client(
                    timeout=self.timeout,
                    follow_redirects=False,
                ) as client:
                    response = client.post(
                        f"{self.base_url}{endpoint}",
                        json=payload,
                    )

                    response.raise_for_status()

                    # Línea ~60, justo donde haces `return response.json()`
                    payload = response.json()

                    # isinstance estrecha el tipo de Any a dict. Además protege en
                    # tiempo de ejecución si Ollama devuelve algo que no es un objeto JSON.
                    if not isinstance(payload, dict):
                        raise RuntimeError("Unexpected response format from the LLM provider.")

                    return payload

            except (
                httpx.ConnectError,
                httpx.TimeoutException,
                httpx.NetworkError,
            ) as exc:
                last_error = exc

            except httpx.HTTPStatusError as exc:
                # Retry only transient server failures.
                status = exc.response.status_code

                if status < 500 or status == 501:
                    raise LLMProviderError("The AI provider rejected the request.") from None

                last_error = exc

            except (ValueError, json.JSONDecodeError):
                raise LLMProviderError("The AI provider returned an invalid response.") from None

            if attempt < self.settings.ai_max_retries:
                delay = min(
                    self.settings.ai_retry_base_delay_seconds * (2**attempt),
                    self.settings.ai_retry_max_delay_seconds,
                )

                # Small jitter prevents synchronized retry storms.
                time.sleep(delay + random.uniform(0, delay * 0.2))

        raise LLMProviderError("The AI provider is temporarily unavailable.") from last_error

    def generate(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        max_tokens: int = 1000,
        temperature: float = 0.2,
    ) -> LLMResult:
        """Generate text using Ollama's chat endpoint."""

        payload = {
            "model": model or self.settings.ai_chat_model,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            "options": {
                "temperature": temperature,
                "num_predict": min(
                    max_tokens,
                    self.settings.ai_max_output_tokens,
                ),
            },
        }

        data = self._request(
            endpoint="/api/chat",
            payload=payload,
        )

        message = data.get("message", {})

        if not isinstance(message, dict):
            raise LLMProviderError("The AI provider returned an invalid response.")

        content = message.get("content")

        if not isinstance(content, str):
            raise LLMProviderError("The AI provider returned an empty response.")

        prompt_tokens = int(data.get("prompt_eval_count", 0) or 0)
        completion_tokens = int(data.get("eval_count", 0) or 0)

        total_tokens = prompt_tokens + completion_tokens

        estimated_cost = (total_tokens / 1000) * self.settings.ai_local_cost_per_1k_tokens

        return LLMResult(
            content=content,
            input_tokens=prompt_tokens,
            output_tokens=completion_tokens,
            model=data.get("model", payload["model"]),
            finish_reason=data.get("done_reason"),
            estimated_cost=estimated_cost,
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
        """Generate JSON constrained by a Pydantic schema."""

        selected_model = model or self.settings.ai_chat_model

        payload = {
            "model": selected_model,
            "stream": False,
            "format": response_schema.model_json_schema(),
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            "options": {
                "temperature": 0,
                "num_predict": min(
                    max_tokens,
                    self.settings.ai_max_output_tokens,
                ),
            },
        }

        data = self._request(
            endpoint="/api/chat",
            payload=payload,
        )

        content = data.get("message", {}).get("content")

        if not isinstance(content, str):
            raise LLMProviderError("The AI provider returned an invalid structured response.")

        try:
            return response_schema.model_validate_json(content)

        except ValidationError:
            raise LLMProviderError(
                "The AI provider returned data that does not match the schema."
            ) from None

    def stream(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        model: str | None = None,
        max_tokens: int = 1000,
    ) -> Iterator[str]:
        """Stream generated text fragments from Ollama."""

        payload = {
            "model": model or self.settings.ai_chat_model,
            "stream": True,
            "messages": [
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": user_prompt,
                },
            ],
            "options": {
                "temperature": 0.2,
                "num_predict": min(
                    max_tokens,
                    self.settings.ai_max_output_tokens,
                ),
            },
        }

        try:
            with httpx.Client(
                timeout=self.timeout,
                follow_redirects=False,
            ) as client:
                with client.stream(
                    "POST",
                    f"{self.base_url}/api/chat",
                    json=payload,
                ) as response:
                    response.raise_for_status()

                    for line in response.iter_lines():
                        if not line:
                            continue

                        try:
                            data = json.loads(line)

                        except json.JSONDecodeError:
                            raise LLMProviderError(
                                "The AI provider returned invalid stream data."
                            ) from None

                        fragment = data.get("message", {}).get("content", "")

                        if fragment:
                            yield fragment

                        if data.get("done"):
                            return

        except httpx.HTTPError:
            raise LLMProviderError("The AI stream was interrupted.") from None
