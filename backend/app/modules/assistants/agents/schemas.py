"""Validated agent tool contracts."""

import uuid
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ToolInput(BaseModel):
    """Base class for strict tool arguments."""

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
    )


class SearchCustomersInput(ToolInput):
    """Search customers within the active organization."""

    query: str = Field(min_length=2, max_length=100)
    limit: int = Field(default=10, ge=1, le=20)


class ListTasksInput(ToolInput):
    """List tasks within the active organization."""

    status: str | None = Field(default=None, max_length=30)
    priority: str | None = Field(default=None, max_length=30)
    limit: int = Field(default=10, ge=1, le=20)


class SummarizeDealInput(ToolInput):
    """Retrieve a commercial opportunity for summarization."""

    deal_id: uuid.UUID


class CreateTaskInput(ToolInput):
    """Propose a task creation operation."""

    title: str = Field(min_length=3, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    priority: Literal["LOW", "MEDIUM", "HIGH", "URGENT"]
    due_date: date | None = None
    assigned_to_user_id: uuid.UUID | None = None
    customer_id: uuid.UUID | None = None
    deal_id: uuid.UUID | None = None


class AgentToolCall(BaseModel):
    """Validated tool invocation envelope."""

    tool_name: Literal[
        "search_customers",
        "list_tasks",
        "summarize_deal",
        "create_task",
    ]

    arguments: dict[str, Any]


class AgentStepResult(BaseModel):
    """Sanitized tool execution result."""

    tool_name: str
    success: bool
    result: dict[str, Any] | None = None
    error_code: str | None = None
