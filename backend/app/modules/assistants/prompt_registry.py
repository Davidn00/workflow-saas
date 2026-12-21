"""Versioned prompt loading and rendering."""

import json
from pathlib import Path
from typing import Any

from jinja2 import Environment, StrictUndefined

PROMPT_ROOT = Path(__file__).parent / "prompts"

# StrictUndefined prevents silently missing prompt variables.
template_environment = Environment(
    undefined=StrictUndefined,
    autoescape=False,
    keep_trailing_newline=True,
)


class PromptRegistry:
    """Load immutable, versioned prompt templates."""

    @staticmethod
    def _load(
        *,
        version: str,
        locale: str,
        name: str,
    ) -> str:
        """Load a prompt from its versioned directory."""

        if version not in {"v1"}:
            raise ValueError("Unsupported prompt version.")

        if locale not in {"es", "en"}:
            raise ValueError("Unsupported prompt locale.")

        allowed_names = {
            "workspace_system",
            "workspace_user",
        }

        if name not in allowed_names:
            raise ValueError("Unknown prompt name.")

        path = PROMPT_ROOT / version / locale / f"{name}.md"

        try:
            return path.read_text(encoding="utf-8")

        except OSError:
            raise RuntimeError("The requested prompt resource is unavailable.") from None

    @classmethod
    def render(
        cls,
        *,
        version: str,
        locale: str,
        name: str,
        variables: dict[str, Any] | None = None,
    ) -> str:
        """Render a prompt using explicitly provided variables."""

        source = cls._load(
            version=version,
            locale=locale,
            name=name,
        )

        template = template_environment.from_string(source)

        safe_variables = dict(variables or {})

        # Context objects are serialized as JSON instead of being
        # interpolated as arbitrary executable template objects.
        if "context" in safe_variables:
            safe_variables["context_json"] = json.dumps(
                safe_variables.pop("context"),
                ensure_ascii=False,
                default=str,
            )

        return template.render(**safe_variables)
