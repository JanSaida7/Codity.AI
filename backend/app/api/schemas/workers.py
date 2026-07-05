from typing import Optional, List
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field


class WorkerRegisterRequest(BaseModel):
    """Schema for registering a new worker process."""
    worker_name: str = Field(..., min_length=1, max_length=100, description="Display name for worker instance")
    host_name: str = Field(..., min_length=1, max_length=100, description="Physical hostname or container host")
    pid_or_instance_id: str = Field(..., min_length=1, max_length=100, description="PID or instance ID")


class WorkerHeartbeatRequest(BaseModel):
    """Schema for recording worker health heartbeats."""
    cpu_usage: int = Field(..., ge=0, le=100, description="CPU usage percent")
    memory_usage: int = Field(..., ge=0, le=100, description="Memory usage percent")
    active_job_count: int = Field(..., ge=0, description="Currently running job count")
    queue_snapshot: dict = Field(default_factory=dict, description="Active polling snap snapshots metadata")


class WorkerResponse(BaseModel):
    """Schema for returning worker details."""
    id: UUID
    worker_name: str
    host_name: str
    pid_or_instance_id: str
    status: str
    registered_at: datetime
    last_seen_at: datetime

    class Config:
        from_attributes = True


class JobExecutionResponse(BaseModel):
    """Schema for returning task execution run details."""
    id: UUID
    job_id: UUID
    worker_id: Optional[UUID] = None
    attempt_number: int
    status: str
    started_at: datetime
    finished_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class ExecutionStartRequest(BaseModel):
    """Schema for starting a job execution run."""
    attempt_number: int = Field(..., ge=1)


class ExecutionCompleteRequest(BaseModel):
    """Schema for successfully completing a job execution run."""
    attempt_number: int = Field(..., ge=1)
    duration_ms: int = Field(..., ge=0, description="Job runtime length in milliseconds")


class ExecutionFailRequest(BaseModel):
    """Schema for failing a job execution run."""
    attempt_number: int = Field(..., ge=1)
    error_message: str = Field(..., description="Primary failure trace message")
    error_details: Optional[dict] = Field(None, description="Optional stack trace dictionary details")


class ClaimRequest(BaseModel):
    """Schema for worker job claims polling requests."""
    queue_ids: List[UUID] = Field(..., min_items=1, description="List of queue UUIDs to scan")
