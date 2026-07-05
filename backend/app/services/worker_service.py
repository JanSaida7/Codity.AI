from datetime import datetime, timedelta
from typing import Optional, List
from uuid import UUID
import threading
from croniter import croniter

from app.domain.models import Worker, WorkerHeartbeat, JobExecution, DeadLetterQueue, Job, Queue
from app.repositories.worker_repository import WorkerRepository
from app.repositories.job_repository import JobRepository
from app.repositories.queue_repository import QueueRepository
from app.services.project_service import ProjectService
from app.utils.errors import ConflictError, NotFoundError, ForbiddenError, ValidationError


class WorkerService:
    """
    Service layer executing Worker registries, heartbeats updates, concurrent claims, and execution cycles.
    """
    _sqlite_lock = threading.Lock()

    def __init__(
        self,
        worker_repository: WorkerRepository,
        job_repository: JobRepository,
        queue_repository: QueueRepository,
        project_service: ProjectService
    ):
        """
        Initialize the WorkerService.
        
        Args:
            worker_repository: The worker repository.
            job_repository: The job repository.
            queue_repository: The queue repository.
            project_service: The project service.
        """
        self.worker_repo = worker_repository
        self.job_repo = job_repository
        self.queue_repo = queue_repository
        self.project_service = project_service

    def register_worker(self, worker_name: str, host_name: str, pid_or_instance_id: str) -> Worker:
        """
        Register a new worker process.
        
        Args:
            worker_name: Human readable name.
            host_name: Node host name.
            pid_or_instance_id: Process PID or unique instance key string.
            
        Returns:
            Worker: The registered Worker instance.
        """
        worker = Worker(
            worker_name=worker_name,
            host_name=host_name,
            pid_or_instance_id=pid_or_instance_id,
            status="active"
        )
        return self.worker_repo.create(worker)

    def send_heartbeat(
        self,
        worker_id: UUID,
        cpu_usage: int,
        memory_usage: int,
        active_job_count: int,
        queue_snapshot: dict
    ) -> WorkerHeartbeat:
        """
        Record a health snapshot heartbeat for an active worker.
        
        Args:
            worker_id: The worker UUID.
            cpu_usage: Current CPU load percentage.
            memory_usage: Current Memory load percentage.
            active_job_count: Job count currently executing on worker.
            queue_snapshot: Metrics dictionary detailing queue polling activity.
            
        Returns:
            WorkerHeartbeat: The recorded heartbeat.
        """
        worker = self.worker_repo.get_by_id(worker_id)
        if not worker:
            raise NotFoundError("Worker not found")

        # Update worker keep alive metadata
        worker.last_seen_at = datetime.utcnow()
        worker.status = "active"
        self.worker_repo.update()

        hb = WorkerHeartbeat(
            worker_id=worker_id,
            cpu_usage=cpu_usage,
            memory_usage=memory_usage,
            active_job_count=active_job_count,
            queue_snapshot=queue_snapshot
        )
        return self.worker_repo.create_heartbeat(hb)

    def claim_job(self, worker_id: UUID, queue_ids: List[UUID]) -> Optional[Job]:
        """
        Atomically claim a pending task job from the set of selected queues, checking concurrency limits.
        
        Args:
            worker_id: The worker UUID claiming the job.
            queue_ids: A list of candidate Queue UUIDs to poll.
            
        Returns:
            Optional[Job]: The claimed Job instance, or None if no eligible job is found.
        """
        worker = self.worker_repo.get_by_id(worker_id)
        if not worker:
            raise NotFoundError("Worker not found")
        if worker.status != "active":
            raise ValidationError("Worker is not active")

        is_sqlite = (self.job_repo.db.bind.dialect.name == "sqlite")
        if is_sqlite:
            self._sqlite_lock.acquire()
        try:
            # We query the queues matching the IDs, ordered by priority weight descending
            queues = (
                self.queue_repo.db.query(Queue)
                .filter(Queue.id.in_(queue_ids))
                .order_by(Queue.priority.desc())
                .all()
            )

            for q in queues:
                if q.is_paused:
                    continue

                # Count concurrent jobs in this queue currently in claimed or running state
                active_claims = (
                    self.job_repo.db.query(Job)
                    .filter(
                        Job.queue_id == q.id,
                        Job.status.in_(["claimed", "running"])
                    )
                    .count()
                )

                if active_claims >= q.concurrency_limit:
                    continue

                # Select and atomically lock the oldest, highest priority available job
                job = (
                    self.job_repo.db.query(Job)
                    .filter(
                        Job.queue_id == q.id,
                        Job.status == "queued",
                        Job.available_at <= datetime.utcnow()
                    )
                    .order_by(Job.priority.desc(), Job.available_at.asc())
                    .with_for_update(skip_locked=True)
                    .first()
                )

                if job:
                    # Atomically transition state to claimed
                    job.status = "claimed"
                    job.claimed_by_worker_id = worker_id
                    job.claimed_at = datetime.utcnow()
                    job.attempts += 1
                    self.job_repo.update()
                    return job

            return None
        finally:
            if is_sqlite:
                self._sqlite_lock.release()

    def start_execution(self, job_id: UUID, worker_id: UUID, attempt_number: int) -> JobExecution:
        """
        Log the start of a task run execution. Transitions status to 'running'.
        
        Args:
            job_id: The job UUID.
            worker_id: The worker UUID executing it.
            attempt_number: The execution attempt increment.
            
        Returns:
            JobExecution: The created execution record.
        """
        job = self.job_repo.get_by_id(job_id)
        if not job:
            raise NotFoundError("Job not found")

        # Set job status to running
        job.status = "running"
        job.started_at = datetime.utcnow()
        self.job_repo.update()

        ex = JobExecution(
            job_id=job_id,
            worker_id=worker_id,
            attempt_number=attempt_number,
            status="started",
            started_at=datetime.utcnow()
        )
        return self.worker_repo.create_job_execution(ex)

    def complete_execution(
        self,
        job_id: UUID,
        worker_id: UUID,
        attempt_number: int,
        duration_ms: int
    ) -> JobExecution:
        """
        Mark a job run execution as successful. Reschedules cron jobs or completes delayed/immediate tasks.
        
        Args:
            job_id: The job UUID.
            worker_id: The worker UUID.
            attempt_number: The current attempt run number.
            duration_ms: Job run execution length in milliseconds.
            
        Returns:
            JobExecution: The updated execution record.
        """
        job = self.job_repo.get_by_id(job_id)
        if not job:
            raise NotFoundError("Job not found")

        ex = self.worker_repo.get_job_execution(job_id, attempt_number)
        if not ex:
            raise NotFoundError("Job execution record not found")

        # Update execution history to succeeded
        ex.status = "succeeded"
        ex.finished_at = datetime.utcnow()
        ex.duration_ms = duration_ms

        # Check for cron recurring reschedule trigger
        sched = self.job_repo.get_scheduled_job(job_id)
        if sched and sched.schedule_type == "cron" and sched.is_active:
            # Recalculate next periodic execution date/time
            cron_iter = croniter(sched.cron_expression, datetime.utcnow())
            next_run = cron_iter.get_next(datetime)

            # Reschedule this exact same job structure
            job.status = "scheduled"
            job.available_at = next_run
            job.attempts = 0
            job.claimed_by_worker_id = None
            job.claimed_at = None
            job.started_at = None
            
            sched.run_at = next_run
        else:
            job.status = "completed"
            job.finished_at = datetime.utcnow()
            if sched:
                sched.is_active = False

        self.worker_repo.update()
        return ex

    def fail_execution(
        self,
        job_id: UUID,
        worker_id: UUID,
        attempt_number: int,
        error_message: str,
        error_details: Optional[dict] = None
    ) -> JobExecution:
        """
        Handle a task run execution failure. Evaluates retry policies and moves to DLQ if attempts are exhausted.
        
        Args:
            job_id: The job UUID.
            worker_id: The worker UUID.
            attempt_number: Current execution run attempt number.
            error_message: Primary exception message string.
            error_details: Optional structured stack trace parameters.
            
        Returns:
            JobExecution: The finalized execution record.
        """
        job = self.job_repo.get_by_id(job_id)
        if not job:
            raise NotFoundError("Job not found")

        ex = self.worker_repo.get_job_execution(job_id, attempt_number)
        if not ex:
            raise NotFoundError("Job execution record not found")

        # Fetch queue policies
        queue = self.queue_repo.get_by_id(job.queue_id)
        policy = self.queue_repo.get_retry_policy(job.queue_id) if queue else None

        # Check retry thresholds
        max_attempts = policy.max_attempts if policy else job.max_attempts

        if job.attempts < max_attempts:
            # Calculate retry backoff delay
            delay_seconds = 60
            if policy:
                base = policy.base_delay_seconds
                mult = policy.multiplier
                max_d = policy.max_delay_seconds
                
                if policy.retry_type == "fixed":
                    delay_seconds = base
                elif policy.retry_type == "linear":
                    delay_seconds = base * job.attempts
                elif policy.retry_type == "exponential":
                    delay_seconds = base * (mult ** (job.attempts - 1))
                
                delay_seconds = min(delay_seconds, max_d)

            # Reschedule job
            next_available = datetime.utcnow() + timedelta(seconds=delay_seconds)
            job.status = "scheduled"
            job.available_at = next_available
            job.claimed_by_worker_id = None
            job.claimed_at = None
            job.started_at = None

            # Reschedule trigger
            sched = self.job_repo.get_scheduled_job(job_id)
            if sched:
                sched.run_at = next_available
                sched.is_active = True
            
            ex.status = "retried"
        else:
            # Move to DLQ
            job.status = "failed"
            job.finished_at = datetime.utcnow()
            
            dlq = DeadLetterQueue(
                job_id=job_id,
                failure_reason=error_message,
                payload_snapshot=job.payload,
                retry_count=job.attempts
            )
            self.worker_repo.create_dead_letter(dlq)
            ex.status = "failed"

        # Save failure details on execution record
        ex.finished_at = datetime.utcnow()
        ex.error_message = error_message
        ex.error_details = error_details

        self.worker_repo.update()
        return ex

    def list_workers(self) -> List[Worker]:
        """
        List all registered background workers.
        
        Returns:
            List[Worker]: The workers list.
        """
        return self.worker_repo.get_all()

    def get_worker_details(self, worker_id: UUID) -> Worker:
        """
        Retrieve details of a registered worker process by ID.
        
        Args:
            worker_id: Worker UUID.
            
        Returns:
            Worker: The worker instance.
        """
        worker = self.worker_repo.get_by_id(worker_id)
        if not worker:
            raise NotFoundError("Worker not found")
        return worker

    def get_job_executions(self, job_id: UUID, user_id: UUID) -> List[JobExecution]:
        """
        Retrieve execution attempt logs for a specific job. Requires tenancy membership.
        
        Args:
            job_id: Job UUID.
            user_id: Requesting user UUID.
            
        Returns:
            List[JobExecution]: The execution logs list.
        """
        job = self.job_repo.get_by_id(job_id)
        if not job:
            raise NotFoundError("Job not found")

        # Validate tenancy boundary
        self.project_service.get_project(job.project_id, user_id)

        return (
            self.worker_repo.db.query(JobExecution)
            .filter(JobExecution.job_id == job_id)
            .order_by(JobExecution.attempt_number.asc())
            .all()
        )

    def get_project_executions(
        self,
        project_id: UUID,
        user_id: UUID,
        limit: int = 100,
        offset: int = 0
    ) -> List[JobExecution]:
        """
        Retrieve execution attempt logs for all jobs in a project. Requires tenancy membership.
        
        Args:
            project_id: Project UUID.
            user_id: Requesting user UUID.
            limit: Maximum count limit.
            offset: Query pagination offset.
            
        Returns:
            List[JobExecution]: The execution logs list.
        """
        self.project_service.get_project(project_id, user_id)

        return (
            self.worker_repo.db.query(JobExecution)
            .join(Job)
            .filter(Job.project_id == project_id)
            .order_by(JobExecution.started_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def list_dlq(
        self,
        project_id: UUID,
        user_id: UUID,
        limit: int = 100,
        offset: int = 0
    ) -> List[DeadLetterQueue]:
        """
        List all dead-lettered jobs in a project. Requires tenancy membership.
        
        Args:
            project_id: Project UUID.
            user_id: Requesting user UUID.
            limit: Maximum count limit.
            offset: Query pagination offset.
            
        Returns:
            List[DeadLetterQueue]: The DLQ records.
        """
        self.project_service.get_project(project_id, user_id)

        return (
            self.worker_repo.db.query(DeadLetterQueue)
            .join(Job)
            .filter(Job.project_id == project_id)
            .order_by(DeadLetterQueue.failed_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    def retry_dlq_job(self, dlq_id: UUID, user_id: UUID) -> Job:
        """
        Manually resubmit a dead lettered job back to the active queue. Requires Admin/Owner roles.
        
        Args:
            dlq_id: DeadLetterQueue UUID.
            user_id: Requesting user UUID.
            
        Returns:
            Job: The re-enqueued job.
        """
        dlq = (
            self.worker_repo.db.query(DeadLetterQueue)
            .filter(DeadLetterQueue.id == dlq_id)
            .first()
        )
        if not dlq:
            raise NotFoundError("Dead letter queue record not found")

        # Validate tenancy & write permissions
        project = self.project_service.get_project(dlq.job.project_id, user_id)
        self.project_service.org_service.verify_admin_or_owner_membership(
            project.organization_id, user_id
        )

        job = dlq.job
        # Reset task to queued and wipe runtime attempts count
        job.status = "queued"
        job.attempts = 0
        job.available_at = datetime.utcnow()
        job.claimed_by_worker_id = None
        job.claimed_at = None
        job.started_at = None
        job.finished_at = None

        # Remove reference from the DLQ view
        self.worker_repo.db.delete(dlq)
        self.worker_repo.db.commit()
        return job

    def purge_dlq_job(self, dlq_id: UUID, user_id: UUID) -> None:
        """
        Manually purge a dead lettered job. Requires Admin/Owner roles.
        
        Args:
            dlq_id: DeadLetterQueue UUID.
            user_id: Requesting user UUID.
        """
        dlq = (
            self.worker_repo.db.query(DeadLetterQueue)
            .filter(DeadLetterQueue.id == dlq_id)
            .first()
        )
        if not dlq:
            raise NotFoundError("Dead letter queue record not found")

        # Validate tenancy & write permissions
        project = self.project_service.get_project(dlq.job.project_id, user_id)
        self.project_service.org_service.verify_admin_or_owner_membership(
            project.organization_id, user_id
        )

        self.worker_repo.db.delete(dlq)
        self.worker_repo.db.commit()
