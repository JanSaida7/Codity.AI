from typing import Optional
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field


class DeadLetterResponse(BaseModel):
    """Schema for returning dead letter queue details."""
    id: UUID
    job_id: UUID
    failed_at: datetime
    failure_reason: str
    payload_snapshot: dict = Field(default_factory=dict)
    retry_count: int
    created_at: datetime

    class Config:
        from_attributes = True
