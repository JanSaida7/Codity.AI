from typing import Any, List
from uuid import UUID
from fastapi import APIRouter, Depends, status

from app.domain.models import User
from app.dependencies import get_current_user, get_queue_service
from app.api.schemas.queues import (
    QueueCreate,
    QueueUpdate,
    QueueResponse,
    QueueStatsResponse,
    RetryPolicyCreate,
    RetryPolicyResponse,
)
from app.services.queue_service import QueueService

router = APIRouter()


@router.post("/projects/{project_id}", response_model=QueueResponse, status_code=status.HTTP_201_CREATED)
def create_queue(
    project_id: UUID,
    req: QueueCreate,
    current_user: User = Depends(get_current_user),
    queue_service: QueueService = Depends(get_queue_service)
) -> Any:
    """
    Create a new queue under a specific project. Requires Admin or Owner roles in parent organization.
    """
    rpolicy_data = req.retry_policy.model_dump() if req.retry_policy else None
    return queue_service.create_queue(
        name=req.name,
        project_id=project_id,
        user_id=current_user.id,
        priority=req.priority,
        concurrency_limit=req.concurrency_limit,
        retry_policy_data=rpolicy_data
    )


@router.get("/projects/{project_id}", response_model=List[QueueResponse])
def list_queues(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    queue_service: QueueService = Depends(get_queue_service)
) -> Any:
    """
    List all queues belonging to a project. Requires membership.
    """
    return queue_service.list_queues(project_id, current_user.id)


@router.get("/{queue_id}", response_model=QueueResponse)
def get_queue(
    queue_id: UUID,
    current_user: User = Depends(get_current_user),
    queue_service: QueueService = Depends(get_queue_service)
) -> Any:
    """
    Retrieve queue details by ID. Requires membership in parent organization.
    """
    return queue_service.get_queue(queue_id, current_user.id)


@router.patch("/{queue_id}", response_model=QueueResponse)
def update_queue(
    queue_id: UUID,
    req: QueueUpdate,
    current_user: User = Depends(get_current_user),
    queue_service: QueueService = Depends(get_queue_service)
) -> Any:
    """
    Update queue parameters. Requires Admin or Owner roles in parent organization.
    """
    return queue_service.update_queue(
        queue_id=queue_id,
        user_id=current_user.id,
        priority=req.priority,
        concurrency_limit=req.concurrency_limit
    )


@router.delete("/{queue_id}", status_code=status.HTTP_200_OK)
def delete_queue(
    queue_id: UUID,
    current_user: User = Depends(get_current_user),
    queue_service: QueueService = Depends(get_queue_service)
) -> Any:
    """
    Delete a queue. Requires Admin or Owner roles in parent organization.
    """
    queue_service.delete_queue(queue_id, current_user.id)
    return {"message": "Queue deleted successfully"}


@router.post("/{queue_id}/pause", response_model=QueueResponse)
def pause_queue(
    queue_id: UUID,
    current_user: User = Depends(get_current_user),
    queue_service: QueueService = Depends(get_queue_service)
) -> Any:
    """
    Pause worker claims polling on the queue. Requires Admin or Owner roles.
    """
    return queue_service.pause_queue(queue_id, current_user.id)


@router.post("/{queue_id}/resume", response_model=QueueResponse)
def resume_queue(
    queue_id: UUID,
    current_user: User = Depends(get_current_user),
    queue_service: QueueService = Depends(get_queue_service)
) -> Any:
    """
    Resume worker claims polling on the queue. Requires Admin or Owner roles.
    """
    return queue_service.resume_queue(queue_id, current_user.id)


@router.get("/{queue_id}/stats", response_model=QueueStatsResponse)
def get_queue_stats(
    queue_id: UUID,
    current_user: User = Depends(get_current_user),
    queue_service: QueueService = Depends(get_queue_service)
) -> Any:
    """
    Retrieve real-time job execution statistics counts grouped by status. Requires membership.
    """
    return queue_service.get_queue_stats(queue_id, current_user.id)


@router.put("/{queue_id}/retry-policy", response_model=RetryPolicyResponse)
def configure_retry_policy(
    queue_id: UUID,
    req: RetryPolicyCreate,
    current_user: User = Depends(get_current_user),
    queue_service: QueueService = Depends(get_queue_service)
) -> Any:
    """
    Configure or update the queue's retry policy parameters. Requires Admin or Owner roles.
    """
    return queue_service.configure_retry_policy(
        queue_id=queue_id,
        user_id=current_user.id,
        retry_type=req.retry_type,
        max_attempts=req.max_attempts,
        base_delay_seconds=req.base_delay_seconds,
        multiplier=req.multiplier,
        max_delay_seconds=req.max_delay_seconds
    )
