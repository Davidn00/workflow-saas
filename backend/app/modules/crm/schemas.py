"""Pydantic contracts for CRM resources and list responses."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal, TypeVar

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

CustomerStatus = Literal["ACTIVE", "INACTIVE"]
CustomerType = Literal["COMPANY", "PERSON"]
DealStage = Literal["PROSPECTING", "QUALIFICATION", "PROPOSAL", "NEGOTIATION", "WON", "LOST"]
T = TypeVar("T")


class PaginationMetadata(BaseModel):
    """Metadata shared by all paginated CRM collections."""

    page: int
    page_size: int
    total: int
    total_pages: int


class Page[T](BaseModel):
    """Standard list response contract."""

    items: list[T]
    pagination: PaginationMetadata


class CustomerCreate(BaseModel):
    """Fields accepted when creating a customer."""

    name: str = Field(min_length=2, max_length=200)
    customer_type: CustomerType = "COMPANY"
    status: CustomerStatus = "ACTIVE"
    owner_user_id: uuid.UUID | None = None
    industry: str | None = Field(default=None, max_length=100)
    website: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        """Collapse repeated whitespace and reject blank names."""
        normalized = " ".join(value.split())
        if len(normalized) < 2:
            raise ValueError("Customer name must contain at least two characters.")
        return normalized

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return value.lower() if value else None


class CustomerUpdate(BaseModel):
    """Fields that can be changed without replacing the whole customer."""

    name: str | None = Field(default=None, min_length=2, max_length=200)
    customer_type: CustomerType | None = None
    status: CustomerStatus | None = None
    owner_user_id: uuid.UUID | None = None
    industry: str | None = Field(default=None, max_length=100)
    website: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = " ".join(value.split())
        if len(normalized) < 2:
            raise ValueError("Customer name must contain at least two characters.")
        return normalized

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return value.lower() if value else None

    @model_validator(mode="after")
    def require_at_least_one_change(self) -> "CustomerUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied.")
        return self


class CustomerResponse(BaseModel):
    """Public customer representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    created_by_user_id: uuid.UUID
    owner_user_id: uuid.UUID | None
    name: str
    customer_type: CustomerType
    status: CustomerStatus
    industry: str | None
    website: str | None
    email: EmailStr | None
    phone: str | None
    description: str | None
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ContactCreate(BaseModel):
    """Create a contact under a customer."""

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    job_title: str | None = Field(default=None, max_length=120)
    is_primary: bool = False

    @field_validator("first_name", "last_name")
    @classmethod
    def normalize_person_name(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return value.lower() if value else None


class ContactUpdate(BaseModel):
    """Update a contact without changing its customer association."""

    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=40)
    job_title: str | None = Field(default=None, max_length=120)
    is_primary: bool | None = None

    @field_validator("first_name", "last_name")
    @classmethod
    def normalize_person_name(cls, value: str | None) -> str | None:
        return " ".join(value.split()) if value is not None else None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr | None) -> str | None:
        return value.lower() if value else None

    @model_validator(mode="after")
    def require_at_least_one_change(self) -> "ContactUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied.")
        return self


class ContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    customer_id: uuid.UUID
    created_by_user_id: uuid.UUID
    first_name: str
    last_name: str
    email: EmailStr | None
    phone: str | None
    job_title: str | None
    is_primary: bool
    created_at: datetime
    updated_at: datetime


class CustomerNoteCreate(BaseModel):
    """Create an internal note; the author is always taken from auth context."""

    body: str = Field(min_length=1, max_length=10000)

    @field_validator("body")
    @classmethod
    def normalize_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Note body cannot be blank.")
        return value


class CustomerNoteUpdate(BaseModel):
    body: str = Field(min_length=1, max_length=10000)

    @field_validator("body")
    @classmethod
    def normalize_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Note body cannot be blank.")
        return value


class CustomerNoteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    customer_id: uuid.UUID
    author_user_id: uuid.UUID
    body: str
    created_at: datetime
    updated_at: datetime


class DealCreate(BaseModel):
    """Create a commercial opportunity."""

    customer_id: uuid.UUID
    title: str = Field(min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    amount: Decimal = Field(ge=0, max_digits=14, decimal_places=2)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    owner_user_id: uuid.UUID | None = None
    expected_close_date: date | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        return " ".join(value.split())

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        value = value.strip().upper()
        if not value.isalpha() or len(value) != 3:
            raise ValueError("Currency must be a three-letter ISO code.")
        return value


class DealUpdate(BaseModel):
    """Update non-stage opportunity fields."""

    customer_id: uuid.UUID | None = None
    title: str | None = Field(default=None, min_length=2, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    amount: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    owner_user_id: uuid.UUID | None = None
    expected_close_date: date | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str | None) -> str | None:
        return " ".join(value.split()) if value is not None else None

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip().upper()
        if not value.isalpha() or len(value) != 3:
            raise ValueError("Currency must be a three-letter ISO code.")
        return value

    @model_validator(mode="after")
    def require_at_least_one_change(self) -> "DealUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied.")
        return self


class DealStageUpdate(BaseModel):
    """Explicit command to transition an opportunity in the pipeline."""

    stage: DealStage
    lost_reason: str | None = Field(default=None, max_length=500)


class DealResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    customer_id: uuid.UUID
    created_by_user_id: uuid.UUID
    owner_user_id: uuid.UUID
    title: str
    description: str | None
    stage: DealStage
    amount: Decimal
    currency: str
    expected_close_date: date | None
    actual_close_date: date | None
    lost_reason: str | None
    created_at: datetime
    updated_at: datetime


class CurrencyMetric(BaseModel):
    currency: str
    amount: Decimal


class DealMetricsResponse(BaseModel):
    open_count: int
    won_count: int
    lost_count: int
    open_amount_by_currency: list[CurrencyMetric]
    won_amount_by_currency: list[CurrencyMetric]
