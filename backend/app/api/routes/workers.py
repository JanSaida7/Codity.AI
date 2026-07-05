from typing import Any, List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, status

from app.dependencies import get_worker_service
from app.api.schemas.workers import (
    WorkerRegisterRequest,
    WorkerHeartbeatRequest,
    WorkerResponse,
    JobExecutionResponse,
    ExecutionStartRequest,
    ExecutionCompleteRequest,
    ExecutionFailRequest,
    ClaimRequest,
)
from app.api.schemas.jobs import JobResponse
from app.services.worker_service import WorkerService

router = APIRouter()


@router.post("", response_model=WorkerResponse, status_code=status.HTTP_201_CREATED)
def register_worker(
    req: WorkerRegisterRequest,
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Register a new background worker process instance.
    """
    return worker_service.register_worker(
        worker_name=req.worker_name,
        host_name=req.host_name,
        pid_or_instance_id=req.pid_or_instance_id
    )


@router.post("/{worker_id}/heartbeat", status_code=status.HTTP_200_OK)
def send_heartbeat(
    worker_id: UUID,
    req: WorkerHeartbeatRequest,
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Submit a keep-alive heartbeat metrics snapshot for a registered worker.
    """
    worker_service.send_heartbeat(
        worker_id=worker_id,
        cpu_usage=req.cpu_usage,
        memory_usage=req.memory_usage,
        active_job_count=req.active_job_count,
        queue_snapshot=req.queue_snapshot
    )
    return {"status": "ok"}


@router.post("/{worker_id}/claim", response_model=Optional[JobResponse])
def claim_job(
    worker_id: UUID,
    req: ClaimRequest,
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Request and atomically claim the next eligible job from the specified queues.
    """
    return worker_service.claim_job(
        worker_id=worker_id,
        queue_ids=req.queue_ids
    )


@router.post("/jobs/{job_id}/executions/{worker_id}/start", response_model=JobExecutionResponse)
def start_execution(
    job_id: UUID,
    worker_id: UUID,
    req: ExecutionStartRequest,
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Mark a claimed job as 'running' and log the start of the execution attempt.
    """
    return worker_service.start_execution(
        job_id=job_id,
        worker_id=worker_id,
        attempt_number=req.attempt_number
    )


@router.post("/jobs/{job_id}/executions/{worker_id}/complete", response_model=JobExecutionResponse)
def complete_execution(
    job_id: UUID,
    worker_id: UUID,
    req: ExecutionCompleteRequest,
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Mark an execution attempt as successful. Triggers periodic rescheduling for cron jobs.
    """
    return worker_service.complete_execution(
        job_id=job_id,
        worker_id=worker_id,
        attempt_number=req.attempt_number,
        duration_ms=req.duration_ms
    )


@router.post("/jobs/{job_id}/executions/{worker_id}/fail", response_model=JobExecutionResponse)
def fail_execution(
    job_id: UUID,
    worker_id: UUID,
    req: ExecutionFailRequest,
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Mark an execution attempt as failed. Triggers retries or dead-letter redirection.
    """
    return worker_service.fail_execution(
        job_id=job_id,
        worker_id=worker_id,
        attempt_number=req.attempt_number,
        error_message=req.error_message,
        error_details=req.error_details
    )


@router.get("", response_model=List[WorkerResponse])
def list_workers(
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    List all registered background workers.
    """
    return worker_service.list_workers()


@router.get("/{worker_id}", response_model=WorkerResponse)
def get_worker(
    worker_id: UUID,
    worker_service: WorkerService = Depends(get_worker_service)
) -> Any:
    """
    Retrieve details of a registered worker process by ID.
    """
    return worker_service.get_worker_details(worker_id)
