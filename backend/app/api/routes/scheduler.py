from typing import Any
from fastapi import APIRouter, Depends, status

from app.dependencies import get_scheduler_service
from app.services.scheduler_service import SchedulerService

router = APIRouter()


@router.post("/enqueue", status_code=status.HTTP_200_OK)
def trigger_enqueue(
    scheduler_service: SchedulerService = Depends(get_scheduler_service)
) -> Any:
    """
    Trigger scheduled/delayed/cron job enqueuing to make ready jobs available for claiming.
    """
    count = scheduler_service.enqueue_ready_jobs()
    return {"enqueued_count": count}


@router.post("/rescue", status_code=status.HTTP_200_OK)
def trigger_rescue(
    heartbeat_timeout_seconds: int = 300,
    scheduler_service: SchedulerService = Depends(get_scheduler_service)
) -> Any:
    """
    Trigger crashed worker detection and recover/DLQ any abandoned claimed or running jobs.
    """
    count = scheduler_service.rescue_zombie_jobs(heartbeat_timeout_seconds=heartbeat_timeout_seconds)
    return {"rescued_count": count}
