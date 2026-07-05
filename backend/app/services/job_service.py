from datetime import datetime, timedelta
from typing import Optional, List
from uuid import UUID
from croniter import croniter

from app.domain.models import Job, ScheduledJob
from app.repositories.job_repository import JobRepository
from app.services.queue_service import QueueService
from app.services.project_service import ProjectService
from app.services.organization_service import OrganizationService
from app.utils.errors import ConflictError, NotFoundError, ForbiddenError, ValidationError


class JobService:
    """
    Service layer orchestrating Job validation, delayed/cron calculations, batch creation, and cancellation.
    """

    def __init__(
        self,
        job_repository: JobRepository,
        queue_service: QueueService,
        project_service: ProjectService,
        org_service: OrganizationService
    ):
        """
        Initialize the JobService.
        
        Args:
            job_repository: The job repository.
            queue_service: The queue service.
            project_service: The project service.
            org_service: The organization service.
        """
        self.job_repo = job_repository
        self.queue_service = queue_service
        self.project_service = project_service
        self.org_service = org_service

    def create_job(
        self,
        project_id: UUID,
        queue_id: UUID,
        user_id: UUID,
        job_type: str,
        payload: dict,
        priority: int = 0,
        delay_seconds: Optional[int] = None,
        scheduled_for: Optional[datetime] = None,
        cron_expression: Optional[str] = None,
        timezone: Optional[str] = "UTC"
    ) -> Job:
        """
        Create a single immediate, delayed, scheduled, or recurring (cron) job.
        
        Args:
            project_id: Project UUID.
            queue_id: Queue UUID.
            user_id: Requesting user UUID.
            job_type: Logical name identifying the job type.
            payload: JSON execution arguments payload dictionary.
            priority: Execution priority weight.
            delay_seconds: Delay wait in seconds before job becomes available.
            scheduled_for: Future target datetime to execute.
            cron_expression: standard 5-field periodic cron rule.
            timezone: Timezone identifier.
            
        Returns:
            Job: The created Job record.
        """
        # Resolve project and queue (handles organization membership validation)
        project = self.project_service.get_project(project_id, user_id)
        queue = self.queue_service.get_queue(queue_id, user_id)

        # Verify queue is part of this project
        if queue.project_id != project_id:
            raise ConflictError("Queue does not belong to the specified project")

        # Verify write authorization (admin or owner)
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        # Validate scheduler options (only one allowed)
        sched_params = sum(1 for p in [delay_seconds is not None, scheduled_for is not None, cron_expression is not None] if p)
        if sched_params > 1:
            raise ValidationError("Specify only one of: delay_seconds, scheduled_for, or cron_expression")

        status = "queued"
        available_at = datetime.utcnow()
        schedule_type = None

        if delay_seconds is not None:
            if delay_seconds < 0:
                raise ValidationError("delay_seconds cannot be negative")
            status = "scheduled"
            available_at = datetime.utcnow() + timedelta(seconds=delay_seconds)
            schedule_type = "delayed"

        elif scheduled_for is not None:
            status = "scheduled"
            available_at = scheduled_for
            schedule_type = "scheduled"

        elif cron_expression is not None:
            if not croniter.is_valid(cron_expression):
                raise ValidationError(f"Invalid cron expression: '{cron_expression}'")
            status = "scheduled"
            # Get first cron activation target datetime
            cron_iter = croniter(cron_expression, datetime.utcnow())
            available_at = cron_iter.get_next(datetime)
            schedule_type = "cron"

        # Resolve attempts max limit from queue policy
        max_attempts = queue.retry_policy.max_attempts if queue.retry_policy else 3

        # Create job
        job = Job(
            project_id=project_id,
            queue_id=queue_id,
            created_by_user_id=user_id,
            job_type=job_type,
            payload=payload,
            status=status,
            priority=priority,
            available_at=available_at,
            max_attempts=max_attempts
        )
        saved_job = self.job_repo.create(job)

        # If scheduled, create mapping
        if schedule_type:
            sched = ScheduledJob(
                job_id=saved_job.id,
                schedule_type=schedule_type,
                run_at=available_at,
                cron_expression=cron_expression,
                timezone=timezone,
                is_active=True
            )
            self.job_repo.create_scheduled_job(sched)

        return saved_job

    def bulk_create_jobs(
        self,
        project_id: UUID,
        queue_id: UUID,
        user_id: UUID,
        jobs_list: List[dict]
    ) -> List[Job]:
        """
        Bulk create a batch of immediate execution jobs in a single request transaction.
        
        Args:
            project_id: Project UUID.
            queue_id: Queue UUID.
            user_id: Requesting user UUID.
            jobs_list: List of payload dicts containing job_type, payload, priority.
            
        Returns:
            List[Job]: The saved Jobs list.
        """
        project = self.project_service.get_project(project_id, user_id)
        queue = self.queue_service.get_queue(queue_id, user_id)

        if queue.project_id != project_id:
            raise ConflictError("Queue does not belong to the specified project")

        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        max_attempts = queue.retry_policy.max_attempts if queue.retry_policy else 3
        created_jobs = []

        for item in jobs_list:
            if "job_type" not in item:
                raise ValidationError("Each job in batch must specify 'job_type'")
            
            job = Job(
                project_id=project_id,
                queue_id=queue_id,
                created_by_user_id=user_id,
                job_type=item["job_type"],
                payload=item.get("payload", {}),
                status="queued",
                priority=item.get("priority", 0),
                available_at=datetime.utcnow(),
                max_attempts=max_attempts
            )
            created_jobs.append(self.job_repo.create(job))

        return created_jobs

    def get_job(self, job_id: UUID, user_id: UUID) -> Job:
        """
        Retrieve job details. Requires membership.
        
        Args:
            job_id: Job UUID.
            user_id: Requesting user UUID.
            
        Returns:
            Job: The job.
        """
        job = self.job_repo.get_by_id(job_id)
        if not job:
            raise NotFoundError("Job not found")

        self.project_service.get_project(job.project_id, user_id)
        return job

    def list_jobs(
        self,
        project_id: UUID,
        user_id: UUID,
        queue_id: Optional[UUID] = None,
        status: Optional[str] = None,
        job_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Job]:
        """
        Search and list project jobs. Requires membership.
        
        Args:
            project_id: Project UUID.
            user_id: Requesting user UUID.
            queue_id: Optional queue filter.
            status: Optional status filter.
            job_type: Optional job type name filter.
            limit: Maximum count query limit.
            offset: Offset pagination offset.
            
        Returns:
            List[Job]: Job records.
        """
        self.project_service.get_project(project_id, user_id)
        return self.job_repo.list_jobs(
            project_id=project_id,
            queue_id=queue_id,
            status=status,
            job_type=job_type,
            limit=limit,
            offset=offset
        )

    def cancel_job(self, job_id: UUID, user_id: UUID) -> Job:
        """
        Cancel a pending (queued or scheduled) job. Requires Admin/Owner roles.
        
        Args:
            job_id: Job UUID.
            user_id: Requesting user UUID.
            
        Returns:
            Job: The cancelled job.
        """
        job = self.job_repo.get_by_id(job_id)
        if not job:
            raise NotFoundError("Job not found")

        project = self.project_service.get_project(job.project_id, user_id)
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        if job.status not in ("queued", "scheduled"):
            raise ConflictError(f"Cannot cancel a job in '{job.status}' state")

        job.status = "cancelled"

        # Deactivate associated scheduled execution trigger
        sched = self.job_repo.get_scheduled_job(job_id)
        if sched:
            sched.is_active = False

        self.job_repo.update()
        return job
