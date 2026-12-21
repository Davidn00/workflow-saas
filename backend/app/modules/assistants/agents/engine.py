"""Bounded and permission-aware agent orchestration."""

import time
from collections.abc import Callable
from typing import Any

from pydantic import ValidationError

from app.core.config import get_settings
from app.core.exceptions import ApplicationError
from app.modules.assistants.agents.schemas import AgentStepResult
from app.modules.assistants.agents.tools import (
    AgentToolRegistry,
)


class AgentEngine:
    """Execute only approved tools under bounded execution limits."""

    def __init__(
        self,
        registry: AgentToolRegistry,
        permission_checker: Callable[[str], bool],
    ) -> None:
        self.registry = registry
        self.permission_checker = permission_checker
        self.settings = get_settings()

    def execute(
        self,
        *,
        tool_name: str,
        arguments: dict[str, Any],
        step_number: int,
        previous_tool_calls: int,
        started_at: float,
    ) -> AgentStepResult:
        """Validate, authorize and execute a single tool call."""

        # Prevent unlimited recursive agent execution.
        if step_number > self.settings.ai_agent_max_steps:
            raise ApplicationError("ai_agent_step_limit", 429)

        if previous_tool_calls >= self.settings.ai_agent_max_tool_calls:
            raise ApplicationError("ai_agent_tool_limit", 429)

        elapsed = time.monotonic() - started_at

        if elapsed >= self.settings.ai_agent_timeout_seconds:
            raise ApplicationError("ai_agent_timeout", 408)

        tool = self.registry.get(tool_name)

        # Permissions are checked before every tool invocation.
        if not self.permission_checker(tool.permission):
            raise ApplicationError("permission_denied", 403)

        try:
            validated = tool.input_schema.model_validate(arguments)

        except ValidationError:
            return AgentStepResult(
                tool_name=tool_name,
                success=False,
                error_code="validation_error",
            )

        # Write tools must never be executed by the agent engine.
        if tool.write_operation:
            raise ApplicationError(
                "ai_write_requires_confirmation",
                409,
            )

        result = tool.handler(validated)

        return AgentStepResult(
            tool_name=tool_name,
            success=True,
            result=result,
        )
