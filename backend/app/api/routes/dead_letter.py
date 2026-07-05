from typing import Any, List
from uuid import UUID
from fastapi import APIRouter, Depends, Query, status, Response

from app.domain.models import User
from app.dependencies import get_current_user, get_worker_service
from app.api.schemas.dead_letter import DeadLetterResponse
from app.api.schemas.jobs import JobResponse
from app.services.worker_service import WorkerService

router = APIRouter()


@router.get("/projects/{project_id}", response_model=List[DeadLetterResponse])
def list_dlq(
    project_id: UUID,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    List all dead-lettered jobs inside a project. Requires organization membership.
    """
    return worker_service.list_dlq(
        project_id=project_id,
        user_id=current_user.id,
        limit=limit,
        offset=offset
    )


@router.post("/{dlq_id}/retry", response_model=JobResponse)
def retry_dlq_job(
    dlq_id: UUID,
    current_user: User = Depends(get_current_user),
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Manually resubmit a dead lettered job back to the active queue. Requires Admin or Owner roles.
    """
    return worker_service.retry_dlq_job(dlq_id=dlq_id, user_id=current_user.id)


@router.delete("/{dlq_id}", status_code=status.HTTP_204_NO_CONTENT)
def purge_dlq_job(
    dlq_id: UUID,
    current_user: User = Depends(get_current_user),
    worker_service: WorkerService = Depends(get_worker_service)
) -> None:
    """
    Manually purge a dead lettered job from the Dead Letter Queue. Requires Admin or Owner roles.
    """
    worker_service.purge_dlq_job(dlq_id=dlq_id, user_id=current_user.id)
