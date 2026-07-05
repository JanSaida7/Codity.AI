from typing import Optional, List, Any
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field


class JobCreate(BaseModel):
    """Schema for creating a single job (immediate, delayed, scheduled, or cron)."""
    job_type: str = Field(..., min_length=1, max_length=100, description="Logical name identifying task class")
    payload: dict = Field(default_factory=dict, description="Task execution arguments dictionary")
    priority: int = Field(0, description="Execution priority weighting factor")
    delay_seconds: Optional[int] = Field(None, description="Delay execution wait in seconds")
    scheduled_for: Optional[datetime] = Field(None, description="Exact future activation datetime target")
    cron_expression: Optional[str] = Field(None, description="5-field recurring cron format definition")
    timezone: str = Field("UTC", description="Cron execution timezone")


class BatchCreate(BaseModel):
    """Schema for creating multiple jobs in a single request transaction."""
    jobs: List[JobCreate] = Field(..., min_items=1, description="List of job payloads to create")


class ScheduledJobResponse(BaseModel):
    """Schema representing future activation configurations on a job."""
    id: UUID
    schedule_type: str
    run_at: datetime
    cron_expression: Optional[str] = None
    timezone: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class JobResponse(BaseModel):
    """Schema for returning job details."""
    id: UUID
    project_id: UUID
    queue_id: UUID
    created_by_user_id: Optional[UUID] = None
    job_type: str
    payload: dict
    status: str
    priority: int
    available_at: datetime
    attempts: int
    max_attempts: int
    claimed_by_worker_id: Optional[UUID] = None
    claimed_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None
    last_error: Optional[str] = None
    idempotency_key: Optional[str] = None
    created_at: datetime
    scheduled_job: Optional[ScheduledJobResponse] = None

    class Config:
        from_attributes = True
