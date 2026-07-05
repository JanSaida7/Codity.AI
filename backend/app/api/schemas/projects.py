from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    """Schema for creating a new project."""
    name: str = Field(..., min_length=1, max_length=100, description="Project display name")
    slug: str = Field(..., min_length=1, max_length=100, description="Project URL slug unique inside organization")


class ProjectUpdate(BaseModel):
    """Schema for updating project details."""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    slug: Optional[str] = Field(None, min_length=1, max_length=100)


class ProjectResponse(BaseModel):
    """Schema for returning project details."""
    id: UUID
    organization_id: UUID
    name: str
    slug: str
    created_by_user_id: Optional[UUID] = None
    created_at: datetime

    class Config:
        from_attributes = True
