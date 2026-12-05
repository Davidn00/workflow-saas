"""Organization and membership Pydantic schemas."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class OrganizationCreate(BaseModel):
    """Organization creation request."""

    name: str = Field(min_length=2, max_length=150)


class OrganizationResponse(BaseModel):
    """Public organization representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    is_active: bool
    created_at: datetime


class MembershipResponse(BaseModel):
    """Organization membership representation."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    user_id: uuid.UUID
    role_id: uuid.UUID
    status: Literal["PENDING", "ACTIVE", "SUSPENDED"]
    created_at: datetime


class InvitationCreate(BaseModel):
    """Create a new organization invitation."""

    email: EmailStr
    role_id: uuid.UUID


class InvitationResponse(BaseModel):
    """Public invitation metadata."""

    id: uuid.UUID
    organization_id: uuid.UUID
    email: EmailStr
    role_id: uuid.UUID
    expires_at: datetime


class InvitationAccept(BaseModel):
    """Accept an organization invitation."""

    token: str = Field(min_length=32, max_length=256)


class MembershipStatusUpdate(BaseModel):
    """Update the status of an organization membership."""

    status: Literal["ACTIVE", "SUSPENDED"]


class MembershipRoleUpdate(BaseModel):
    """Change the role assigned to an organization member."""

    role_id: uuid.UUID
