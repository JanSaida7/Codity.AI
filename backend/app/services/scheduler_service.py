from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.domain.models import Job, Worker, DeadLetterQueue
from app.repositories.job_repository import JobRepository
from app.repositories.worker_repository import WorkerRepository


class SchedulerService:
    """
    Service layer coordinating scheduled job activation and crashed/offline worker zombie rescues.
    """

    def __init__(
        self,
        db: Session,
        job_repository: JobRepository,
        worker_repository: WorkerRepository
    ):
        """
        Initialize the SchedulerService.
        
        Args:
            db: The database session.
            job_repository: The job repository.
            worker_repository: The worker repository.
        """
        self.db = db
        self.job_repo = job_repository
        self.worker_repo = worker_repository

    def enqueue_ready_jobs(self) -> int:
        """
        Scan for scheduled jobs whose activation time has arrived, and transition them to queued status.
        
        Returns:
            int: The count of jobs successfully transitioned to 'queued'.
        """
        now = datetime.utcnow()
        # Find jobs in 'scheduled' state that are now eligible to run
        jobs = (
            self.db.query(Job)
            .filter(
                Job.status == "scheduled",
                Job.available_at <= now
            )
            .all()
        )

        for job in jobs:
            job.status = "queued"

        self.db.commit()
        return len(jobs)

    def rescue_zombie_jobs(self, heartbeat_timeout_seconds: int = 300) -> int:
        """
        Scan for dead workers (missing heartbeats) and recover any claimed/running jobs.
        
        Args:
            heartbeat_timeout_seconds: Timeout threshold in seconds after which a worker is considered offline.
            
        Returns:
            int: The count of rescued jobs.
        """
        cutoff_time = datetime.utcnow() - timedelta(seconds=heartbeat_timeout_seconds)
        
        # Find active workers that haven't sent a heartbeat within the threshold
        dead_workers = (
            self.db.query(Worker)
            .filter(
                Worker.status == "active",
                Worker.last_seen_at < cutoff_time
            )
            .all()
        )

        rescued_count = 0

        for worker in dead_workers:
            worker.status = "dead"
            
            # Retrieve all active jobs claimed/running by this worker
            abandoned_jobs = (
                self.db.query(Job)
                .filter(
                    Job.claimed_by_worker_id == worker.id,
                    Job.status.in_(["claimed", "running"])
                )
                .all()
            )

            for job in abandoned_jobs:
                if job.attempts < job.max_attempts:
                    # Return to queue for replication
                    job.status = "queued"
                    job.claimed_by_worker_id = None
                    job.claimed_at = None
                    job.started_at = None
                else:
                    # Redirect to DLQ
                    job.status = "failed"
                    job.finished_at = datetime.utcnow()
                    
                    dlq = DeadLetterQueue(
                        job_id=job.id,
                        failure_reason="Worker node lost liveness connection",
                        payload_snapshot=job.payload,
                        retry_count=job.attempts
                    )
                    self.worker_repo.create_dead_letter(dlq)

                # Reset scheduler trigger status if it exists
                sched = self.job_repo.get_scheduled_job(job.id)
                if sched:
                    sched.is_active = (job.status == "queued")

                rescued_count += 1

        if dead_workers or rescued_count > 0:
            self.db.commit()

        return rescued_count
