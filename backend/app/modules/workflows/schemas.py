"""Pydantic contracts for workflows and approval requests."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

ConditionOperator = Literal[
    "eq",
    "ne",
    "in",
    "not_in",
    "gt",
    "gte",
    "lt",
    "lte",
    "exists",
]

WorkflowStatus = Literal["DRAFT", "PUBLISHED", "ARCHIVED"]

ApprovalStatus = Literal[
    "PENDING",
    "APPROVED",
    "REJECTED",
    "CANCELLED",
]

StepStatus = Literal[
    "PENDING",
    "APPROVED",
    "REJECTED",
    "SKIPPED",
]

DecisionType = Literal["APPROVED", "REJECTED"]


class WorkflowInput(BaseModel):
    """Base contract that rejects undeclared HTTP fields."""

    model_config = ConfigDict(extra="forbid")


class ConditionDefinition(WorkflowInput):
    """Safe declarative condition evaluated against request payload."""

    field: str = Field(
        min_length=1,
        max_length=64,
        pattern=r"^[a-zA-Z][a-zA-Z0-9_]*$",
    )

    operator: ConditionOperator

    # Conditions accept JSON-compatible scalar values or scalar lists.
    value: str | int | float | bool | None | list[str | int | float | bool] = None

    @model_validator(mode="after")
    def validate_operator_value(self) -> "ConditionDefinition":
        """Validate operator-specific value requirements."""

        if self.operator == "exists":
            if self.value is not None:
                raise ValueError("The exists operator does not accept a value.")

        elif self.value is None:
            raise ValueError("This condition operator requires a value.")

        if self.operator in {"in", "not_in"}:
            if not isinstance(self.value, list) or not self.value:
                raise ValueError("The in and not_in operators require a non-empty list.")

        elif isinstance(self.value, list):
            raise ValueError("Only in and not_in operators accept a list.")

        if self.operator in {"gt", "gte", "lt", "lte"}:
            if isinstance(self.value, bool) or not isinstance(
                self.value,
                (int, float),
            ):
                raise ValueError("Comparison operators require a numeric value.")

        return self


class WorkflowStepDefinition(WorkflowInput):
    """Configuration of an individual sequential approval step."""

    name: str = Field(min_length=2, max_length=150)

    approver_user_id: uuid.UUID

    condition: ConditionDefinition | None = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = " ".join(value.split())

        if len(normalized) < 2:
            raise ValueError("Step name must contain at least 2 characters.")

        return normalized


class WorkflowDefinition(WorkflowInput):
    """Complete editable workflow definition."""

    steps: list[WorkflowStepDefinition] = Field(
        min_length=1,
        max_length=20,
    )


class WorkflowCreate(WorkflowInput):
    """Create a new workflow draft."""

    name: str = Field(min_length=3, max_length=150)

    description: str | None = Field(
        default=None,
        max_length=5000,
    )

    definition: WorkflowDefinition

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = " ".join(value.split())

        if len(normalized) < 3:
            raise ValueError("Workflow name must contain at least 3 characters.")

        return normalized


class WorkflowUpdate(WorkflowInput):
    """Update an existing draft using optimistic concurrency."""

    name: str | None = Field(
        default=None,
        min_length=3,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=5000,
    )

    definition: WorkflowDefinition | None = None

    expected_version: int = Field(ge=1)

    @model_validator(mode="after")
    def validate_update(self) -> "WorkflowUpdate":
        """Require at least one actual modification."""

        changes = self.model_dump(
            exclude={"expected_version"},
            exclude_unset=True,
        )

        if not changes:
            raise ValueError("At least one field must be supplied.")

        return self


class WorkflowResponse(BaseModel):
    """Public workflow representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    description: str | None
    status: WorkflowStatus
    definition: dict[str, Any]
    version: int
    created_by_user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class WorkflowVersionResponse(BaseModel):
    """Published immutable workflow version."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    workflow_id: uuid.UUID
    version_number: int
    definition_snapshot: dict[str, Any]
    published_by_user_id: uuid.UUID
    published_at: datetime


class ApprovalCreate(WorkflowInput):
    """Create an approval request from a published workflow version."""

    workflow_version_id: uuid.UUID

    title: str = Field(min_length=3, max_length=200)

    description: str | None = Field(
        default=None,
        max_length=5000,
    )

    payload: dict[str, Any] = Field(
        default_factory=dict,
    )

    expires_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("expires_at")
    @classmethod
    def validate_expiration_timezone(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("expires_at must include a timezone.")

        return value


class ApprovalDecisionInput(WorkflowInput):
    """Approve or reject the currently active step."""

    decision: DecisionType

    comment: str | None = Field(
        default=None,
        max_length=5000,
    )
    # The client must submit the request version it previously retrieved.
    expected_version: int = Field(ge=1)

    @field_validator("comment")
    @classmethod
    def normalize_comment(cls, value: str | None) -> str | None:
        if value is None:
            return None

        normalized = value.strip()

        return normalized or None


class ApprovalCancellationInput(WorkflowInput):
    """Cancel an existing pending request."""

    reason: str = Field(
        min_length=3,
        max_length=2000,
    )

    # Protect cancellation against concurrent modifications.
    expected_version: int = Field(ge=1)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        normalized = value.strip()

        if len(normalized) < 3:
            raise ValueError("Cancellation reason is required.")

        return normalized


class ApprovalStepResponse(BaseModel):
    """Public approval step representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    request_id: uuid.UUID
    step_index: int
    name: str
    approver_user_id: uuid.UUID
    status: StepStatus
    condition_result: bool
    created_at: datetime
    activated_at: datetime | None
    completed_at: datetime | None


class ApprovalDecisionResponse(BaseModel):
    """Public representation of an individual decision."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    request_id: uuid.UUID
    step_id: uuid.UUID
    actor_user_id: uuid.UUID
    decision: DecisionType
    comment: str | None
    created_at: datetime


class ApprovalResponse(BaseModel):
    """Public approval request representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    workflow_version_id: uuid.UUID
    requester_user_id: uuid.UUID
    title: str
    description: str | None
    payload: dict[str, Any]
    status: ApprovalStatus
    current_step_index: int
    expires_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    cancellation_reason: str | None
    version: int
    created_at: datetime
    updated_at: datetime

    steps: list[ApprovalStepResponse] = Field(default_factory=list)


class ApprovalDetailResponse(ApprovalResponse):
    """Approval request including its immutable decision history."""

    decisions: list[ApprovalDecisionResponse] = Field(default_factory=list)
