from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field


class RetryPolicyCreate(BaseModel):
    """Schema for creating/updating a retry policy."""
    retry_type: str = Field("fixed", description="Curve type: fixed, linear, exponential")
    max_attempts: int = Field(3, ge=1, description="Maximum retry execution attempts")
    base_delay_seconds: int = Field(60, ge=1, description="Initial wait delay seconds")
    multiplier: int = Field(2, ge=1, description="Backoff multiplier")
    max_delay_seconds: int = Field(3600, ge=1, description="Cap limit for backoff delay seconds")


class RetryPolicyResponse(BaseModel):
    """Schema for returning retry policy details."""
    id: UUID
    queue_id: UUID
    retry_type: str
    max_attempts: int
    base_delay_seconds: int
    multiplier: int
    max_delay_seconds: int

    class Config:
        from_attributes = True


class QueueCreate(BaseModel):
    """Schema for creating a new queue."""
    name: str = Field(..., min_length=1, max_length=100, description="Queue display name")
    priority: int = Field(0, description="Weighted scheduling priority")
    concurrency_limit: int = Field(10, ge=1, description="Concurrency execution cap")
    retry_policy: Optional[RetryPolicyCreate] = Field(None, description="Optional custom retry policy parameters")


class QueueUpdate(BaseModel):
    """Schema for updating queue parameters."""
    priority: Optional[int] = Field(None)
    concurrency_limit: Optional[int] = Field(None, ge=1)


class QueueResponse(BaseModel):
    """Schema for returning queue details."""
    id: UUID
    project_id: UUID
    name: str
    priority: int
    concurrency_limit: int
    is_paused: bool
    retry_policy_id: Optional[UUID] = None
    created_at: datetime

    class Config:
        from_attributes = True


class QueueStatsResponse(BaseModel):
    """Schema for returning queue real-time execution statistics."""
    queued: int = Field(0)
    scheduled: int = Field(0)
    claimed: int = Field(0)
    running: int = Field(0)
    completed: int = Field(0)
    failed: int = Field(0)
    dead_letter: int = Field(0)
