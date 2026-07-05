from typing import Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, status

from app.domain.models import User
from app.dependencies import get_current_user, get_job_service
from app.api.schemas.jobs import (
    JobCreate,
    BatchCreate,
    JobResponse,
)
from app.services.job_service import JobService

router = APIRouter()


@router.post("/projects/{project_id}/queues/{queue_id}/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    project_id: UUID,
    queue_id: UUID,
    req: JobCreate,
    current_user: User = Depends(get_current_user),
    job_service: JobService = Depends(get_job_service)
) -> Any:
    """
    Create a new task job. Supports immediate, delayed, scheduled, or cron configurations.
    """
    return job_service.create_job(
        project_id=project_id,
        queue_id=queue_id,
        user_id=current_user.id,
        job_type=req.job_type,
        payload=req.payload,
        priority=req.priority,
        delay_seconds=req.delay_seconds,
        scheduled_for=req.scheduled_for,
        cron_expression=req.cron_expression,
        timezone=req.timezone
    )


@router.post("/projects/{project_id}/queues/{queue_id}/jobs/batch", response_model=List[JobResponse], status_code=status.HTTP_201_CREATED)
def create_batch_jobs(
    project_id: UUID,
    queue_id: UUID,
    req: BatchCreate,
    current_user: User = Depends(get_current_user),
    job_service: JobService = Depends(get_job_service)
) -> Any:
    """
    Bulk create a list of immediate execution jobs in a single request transaction.
    """
    jobs_list = [item.model_dump() for item in req.jobs]
    return job_service.bulk_create_jobs(
        project_id=project_id,
        queue_id=queue_id,
        user_id=current_user.id,
        jobs_list=jobs_list
    )


@router.get("/projects/{project_id}/jobs", response_model=List[JobResponse])
def list_jobs(
    project_id: UUID,
    queue_id: Optional[UUID] = None,
    status: Optional[str] = None,
    job_type: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    job_service: JobService = Depends(get_job_service)
) -> Any:
    """
    Search and list jobs belonging to a project with filtering and pagination.
    """
    return job_service.list_jobs(
        project_id=project_id,
        user_id=current_user.id,
        queue_id=queue_id,
        status=status,
        job_type=job_type,
        limit=limit,
        offset=offset
    )


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    job_service: JobService = Depends(get_job_service)
) -> Any:
    """
    Retrieve job details by ID. Requires membership in the parent organization.
    """
    return job_service.get_job(job_id, current_user.id)


@router.post("/{job_id}/cancel", response_model=JobResponse)
def cancel_job(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    job_service: JobService = Depends(get_job_service)
) -> Any:
    """
    Cancel a pending (queued or scheduled) job execution. Requires Admin or Owner roles.
    """
    return job_service.cancel_job(job_id, current_user.id)
