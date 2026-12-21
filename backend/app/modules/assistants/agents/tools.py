"""Explicit AI tool registry."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel


@dataclass(frozen=True)
class ToolDefinition:
    """Tool metadata and strict argument contract."""

    name: str
    permission: str
    input_schema: type[BaseModel]
    write_operation: bool
    handler: Callable[[BaseModel], dict[str, Any]]


class AgentToolRegistry:
    """Allow only explicitly registered domain operations."""

    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}

    def register(self, tool: ToolDefinition) -> None:
        """Register a tool once."""

        if tool.name in self._tools:
            raise ValueError("Tool already registered.")

        self._tools[tool.name] = tool

    def get(self, name: str) -> ToolDefinition:
        """Resolve an allowlisted tool."""

        try:
            return self._tools[name]
        except KeyError:
            raise ValueError("Unknown agent tool.") from None

    def available(self) -> list[str]:
        """Return registered tool names."""

        return sorted(self._tools)
