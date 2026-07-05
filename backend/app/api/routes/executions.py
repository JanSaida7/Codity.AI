from typing import Any, List
from uuid import UUID
from fastapi import APIRouter, Depends, Query

from app.domain.models import User
from app.dependencies import get_current_user, get_worker_service
from app.api.schemas.workers import JobExecutionResponse
from app.services.worker_service import WorkerService

router = APIRouter()


@router.get("/jobs/{job_id}", response_model=List[JobExecutionResponse])
def get_job_executions(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Retrieve all execution attempt logs for a specific job. Requires organization membership.
    """
    return worker_service.get_job_executions(job_id=job_id, user_id=current_user.id)


@router.get("/projects/{project_id}", response_model=List[JobExecutionResponse])
def get_project_executions(
    project_id: UUID,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Retrieve execution attempt logs for all jobs in a project. Requires organization membership.
    """
    return worker_service.get_project_executions(
        project_id=project_id,
        user_id=current_user.id,
        limit=limit,
        offset=offset
    )
