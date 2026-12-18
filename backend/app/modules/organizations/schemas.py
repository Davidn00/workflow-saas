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


class OrganizationRoleResponse(BaseModel):
    """Public information about an organization role."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str


class MemberUserResponse(BaseModel):
    """Minimal public information about an organization member."""

    model_config = ConfigDict(from_attributes=True)

    email: str
    full_name: str


class OrganizationMemberResponse(BaseModel):
    """Organization member with its public user and role information."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    user_id: uuid.UUID
    status: Literal["PENDING", "ACTIVE", "SUSPENDED"]
    created_at: datetime
    user: MemberUserResponse
    role: OrganizationRoleResponse


class CurrentOrganizationContextResponse(BaseModel):
    """Effective organization context for the authenticated frontend."""

    organization: OrganizationResponse
    membership: MembershipResponse
    role_code: str
    role_name: str
    permissions: list[str]


class OrganizationRoleOption(BaseModel):
    """Role available for organization invitations or assignment."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str
    name: str
