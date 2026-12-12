"""Pydantic contracts for task management."""

import uuid
from datetime import date, datetime
from typing import Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TaskPriority = Literal["LOW", "MEDIUM", "HIGH", "URGENT"]

TaskStatus = Literal[
    "TODO",
    "IN_PROGRESS",
    "BLOCKED",
    "COMPLETED",
    "CANCELLED",
]

T = TypeVar("T")


class TaskInput(BaseModel):
    """Base request schema that rejects undeclared HTTP fields."""

    model_config = ConfigDict(extra="forbid")


class PaginationMetadata(BaseModel):
    """Standard pagination metadata."""

    page: int
    page_size: int
    total: int
    total_pages: int


class Page[T](BaseModel):
    """Standard paginated response."""

    items: list[T]
    pagination: PaginationMetadata


class TaskCreate(TaskInput):
    """Fields accepted when creating a task."""

    title: str = Field(min_length=3, max_length=200)

    description: str | None = Field(
        default=None,
        max_length=10000,
    )

    priority: TaskPriority = "MEDIUM"

    due_at: datetime | None = None

    assigned_to_user_id: uuid.UUID | None = None

    customer_id: uuid.UUID | None = None

    deal_id: uuid.UUID | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        """Normalize whitespace and reject empty titles."""
        normalized = " ".join(value.split())

        if len(normalized) < 3:
            raise ValueError("Task title must contain at least 3 characters.")

        return normalized

    @field_validator("due_at")
    @classmethod
    def validate_due_at(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        """Require timezone-aware due dates."""
        if value is not None and value.tzinfo is None:
            raise ValueError("due_at must include a timezone.")

        return value

    @model_validator(mode="after")
    def validate_crm_relationships(self) -> "TaskCreate":
        """A task may reference a customer, an opportunity, or both."""
        return self


class TaskUpdate(TaskInput):
    """Fields that can be modified without changing task status."""

    title: str | None = Field(
        default=None,
        min_length=3,
        max_length=200,
    )

    description: str | None = Field(
        default=None,
        max_length=10000,
    )

    priority: TaskPriority | None = None

    due_at: datetime | None = None

    customer_id: uuid.UUID | None = None

    deal_id: uuid.UUID | None = None

    # The client must send the version it previously retrieved.
    expected_version: int = Field(ge=1)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str | None) -> str | None:
        if value is None:
            return None

        return " ".join(value.split())

    @field_validator("due_at")
    @classmethod
    def validate_due_at(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("due_at must include a timezone.")

        return value

    @model_validator(mode="after")
    def validate_changes(self) -> "TaskUpdate":
        """Require at least one actual task field."""
        changes = self.model_dump(
            exclude={"expected_version"},
            exclude_unset=True,
        )

        if not changes:
            raise ValueError("At least one task field must be supplied.")

        return self

    def validate_non_nullable_fields(self) -> "TaskUpdate":
        """Prevent explicit null values for required database fields."""

        if "title" in self.model_fields_set and self.title is None:
            raise ValueError("Task title cannot be null.")

        if "priority" in self.model_fields_set and self.priority is None:
            raise ValueError("Task priority cannot be null.")

        return self


class TaskTransition(TaskInput):
    """Request to change the status of a task."""

    status: TaskStatus

    expected_version: int = Field(ge=1)

    completion_note: str | None = Field(
        default=None,
        min_length=3,
        max_length=5000,
    )

    @field_validator("completion_note")
    @classmethod
    def normalize_completion_note(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        normalized = value.strip()

        if len(normalized) < 3:
            raise ValueError("Completion note must contain at least 3 characters.")

        return normalized


class TaskReassign(TaskInput):
    """Request to assign a task to another active member."""

    assigned_to_user_id: uuid.UUID

    expected_version: int = Field(ge=1)


class TaskCommentCreate(TaskInput):
    """Create a comment on a task."""

    body: str = Field(min_length=1, max_length=5000)

    @field_validator("body")
    @classmethod
    def normalize_body(cls, value: str) -> str:
        normalized = value.strip()

        if not normalized:
            raise ValueError("Comment cannot be empty.")

        return normalized


class TaskCommentUpdate(TaskInput):
    """Update an existing authored comment."""

    body: str = Field(min_length=1, max_length=5000)

    @field_validator("body")
    @classmethod
    def normalize_body(cls, value: str) -> str:
        normalized = value.strip()

        if not normalized:
            raise ValueError("Comment cannot be empty.")

        return normalized


class TaskCommentResponse(BaseModel):
    """Public representation of a task comment."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    task_id: uuid.UUID
    author_user_id: uuid.UUID
    body: str
    created_at: datetime
    updated_at: datetime


class TaskHistoryResponse(BaseModel):
    """Public representation of a task history entry."""

    id: uuid.UUID
    organization_id: uuid.UUID
    task_id: uuid.UUID
    actor_user_id: uuid.UUID
    action: str
    changes: dict[str, object] | None
    created_at: datetime


class TaskResponse(BaseModel):
    """Public representation of a task."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID

    created_by_user_id: uuid.UUID
    assigned_to_user_id: uuid.UUID

    customer_id: uuid.UUID | None
    deal_id: uuid.UUID | None

    title: str
    description: str | None

    priority: TaskPriority
    status: TaskStatus

    due_at: datetime | None

    completion_note: str | None
    completed_at: datetime | None

    version: int

    created_at: datetime
    updated_at: datetime


class TaskFilters(BaseModel):
    """Internal representation of task list filters."""

    priority: TaskPriority | None = None
    status: TaskStatus | None = None
    assigned_to_user_id: uuid.UUID | None = None
    due_from: date | None = None
    due_to: date | None = None
