from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr


class OrganizationCreate(BaseModel):
    """Schema for creating a new organization."""
    name: str = Field(..., min_length=1, max_length=100, description="Organization display name")
    slug: str = Field(..., min_length=1, max_length=100, description="URL-safe unique identifier")


class OrganizationUpdate(BaseModel):
    """Schema for updating organization details."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    slug: Optional[str] = Field(None, min_length=1, max_length=100)


class OrganizationResponse(BaseModel):
    """Schema for returning organization details."""
    id: UUID
    name: str
    slug: str
    owner_user_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


class MemberAdd(BaseModel):
    """Schema for adding a member to an organization."""
    email: EmailStr = Field(..., description="Email of the user to invite")
    role: str = Field("member", description="Role to assign (member, admin)")


class MemberUpdate(BaseModel):
    """Schema for updating a member's role."""
    role: str = Field(..., description="The new role to assign (member, admin, owner)")


class MemberResponse(BaseModel):
    """Schema for returning member details."""
    user_id: UUID
    email: str
    full_name: Optional[str] = None
    role: str

    class Config:
        from_attributes = True
