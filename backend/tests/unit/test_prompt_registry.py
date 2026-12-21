"""Tests for versioned prompt management."""

import pytest

from app.modules.assistants.prompt_registry import PromptRegistry


def test_spanish_system_prompt() -> None:
    """Spanish prompts must contain the corresponding instructions."""

    prompt = PromptRegistry.render(
        version="v1",
        locale="es",
        name="workspace_system",
    )

    assert "WorkFlow SaaS" in prompt
    assert "español" in prompt


def test_english_system_prompt() -> None:
    """English prompts must be independently versioned."""

    prompt = PromptRegistry.render(
        version="v1",
        locale="en",
        name="workspace_system",
    )

    assert "WorkFlow SaaS" in prompt
    assert "English" in prompt


def test_user_prompt_renders_variables() -> None:
    """User prompt variables are rendered without missing values."""

    prompt = PromptRegistry.render(
        version="v1",
        locale="es",
        name="workspace_user",
        variables={
            "question": "¿Cuáles son mis tareas?",
            "context": {
                "tasks": [],
            },
        },
    )

    assert "¿Cuáles son mis tareas?" in prompt
    assert '"tasks": []' in prompt


def test_unsupported_prompt_version_is_rejected() -> None:
    """Unknown versions cannot silently fall back."""

    with pytest.raises(ValueError):
        PromptRegistry.render(
            version="v99",
            locale="es",
            name="workspace_system",
        )
