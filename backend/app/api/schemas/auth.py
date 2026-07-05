from typing import Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    """Schema for user registration requests."""
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., min_length=6, description="User's plain password (min 6 chars)")
    full_name: Optional[str] = Field(None, max_length=100, description="Optional user full name")


class LoginRequest(BaseModel):
    """Schema for user login requests."""
    email: EmailStr = Field(..., description="User's email address")
    password: str = Field(..., description="User's plain password")


class TokenResponse(BaseModel):
    """Schema for login responses containing JWT."""
    access_token: str = Field(..., description="JWT access token")
    token_type: str = Field("bearer", description="Token type, typically 'bearer'")


class UserResponse(BaseModel):
    """Schema for user detail responses."""
    id: UUID = Field(..., description="User UUID")
    email: EmailStr = Field(..., description="User's email address")
    full_name: Optional[str] = Field(None, description="User's full name")
    is_active: bool = Field(True, description="Whether the user is currently active")

    class Config:
        from_attributes = True


class ChangePasswordRequest(BaseModel):
    """Schema for password updates."""
    old_password: str = Field(..., description="Current password to verify identity")
    new_password: str = Field(..., min_length=6, description="New password (min 6 chars)")
