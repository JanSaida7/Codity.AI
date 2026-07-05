from typing import Optional, List, Dict
from uuid import UUID
from sqlalchemy import func

from app.domain.models import Queue, RetryPolicy, Job
from app.repositories.queue_repository import QueueRepository
from app.services.project_service import ProjectService
from app.services.organization_service import OrganizationService
from app.utils.errors import ConflictError, NotFoundError, ForbiddenError


class QueueService:
    """
    Service managing job queues, retry configurations, pausing states, and aggregated execution statistics.
    """

    def __init__(
        self,
        queue_repository: QueueRepository,
        project_service: ProjectService,
        org_service: OrganizationService
    ):
        """
        Initialize the QueueService.
        
        Args:
            queue_repository: The queue repository.
            project_service: The project service.
            org_service: The organization service.
        """
        self.queue_repo = queue_repository
        self.project_service = project_service
        self.org_service = org_service

    def create_queue(
        self,
        name: str,
        project_id: UUID,
        user_id: UUID,
        priority: int = 0,
        concurrency_limit: int = 10,
        retry_policy_data: Optional[dict] = None
    ) -> Queue:
        """
        Create a new queue under a project. Requires Admin or Owner roles on the parent organization.
        
        Args:
            name: The queue name.
            project_id: The project UUID.
            user_id: Requesting user UUID.
            priority: Queue priority weighting.
            concurrency_limit: Maximum concurrent worker claims allowed.
            retry_policy_data: Optional custom retry policy parameters.
            
        Returns:
            Queue: The created Queue instance.
            
        Raises:
            ConflictError: If the queue name already exists in the project.
        """
        # Fetch project (verifies user organization membership)
        project = self.project_service.get_project(project_id, user_id)

        # Verify admin/owner privileges on the parent organization
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        # Check name uniqueness inside project
        existing = self.queue_repo.get_by_name(project_id, name)
        if existing:
            raise ConflictError("Queue name already exists in this project")

        # Create queue base object
        queue = Queue(
            project_id=project_id,
            name=name,
            priority=priority,
            concurrency_limit=concurrency_limit,
            is_paused=False
        )
        created_queue = self.queue_repo.create(queue)

        # Configure associated retry policy
        rdata = retry_policy_data or {}
        policy = RetryPolicy(
            queue_id=created_queue.id,
            retry_type=rdata.get("retry_type", "fixed"),
            max_attempts=rdata.get("max_attempts", 3),
            base_delay_seconds=rdata.get("base_delay_seconds", 60),
            multiplier=rdata.get("multiplier", 2),
            max_delay_seconds=rdata.get("max_delay_seconds", 3600)
        )
        created_policy = self.queue_repo.create_retry_policy(policy)

        # Link policy back to queue and update
        created_queue.retry_policy_id = created_policy.id
        self.queue_repo.update()

        return created_queue

    def get_queue(self, queue_id: UUID, user_id: UUID) -> Queue:
        """
        Retrieve queue details. Requires membership in the parent organization.
        
        Args:
            queue_id: Queue UUID.
            user_id: Requesting user UUID.
            
        Returns:
            Queue: The Queue instance.
        """
        queue = self.queue_repo.get_by_id(queue_id)
        if not queue:
            raise NotFoundError("Queue not found")

        # Verifies membership via project lookup
        self.project_service.get_project(queue.project_id, user_id)
        return queue

    def list_queues(self, project_id: UUID, user_id: UUID) -> List[Queue]:
        """
        List all queues in a project. Requires membership.
        
        Args:
            project_id: Project UUID.
            user_id: Requesting user UUID.
            
        Returns:
            List[Queue]: Queues inside the project.
        """
        # Verifies membership
        self.project_service.get_project(project_id, user_id)
        return self.queue_repo.get_project_queues(project_id)

    def update_queue(
        self,
        queue_id: UUID,
        user_id: UUID,
        priority: Optional[int] = None,
        concurrency_limit: Optional[int] = None
    ) -> Queue:
        """
        Update queue parameters (priority, concurrency limits). Requires Admin/Owner roles.
        
        Args:
            queue_id: Queue UUID.
            user_id: Requesting user UUID.
            priority: Optional new priority.
            concurrency_limit: Optional new concurrency limit.
            
        Returns:
            Queue: The updated queue.
        """
        queue = self.get_queue(queue_id, user_id)
        project = self.project_service.get_project(queue.project_id, user_id)
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        if priority is not None:
            queue.priority = priority
        if concurrency_limit is not None:
            queue.concurrency_limit = concurrency_limit

        self.queue_repo.update()
        return queue

    def delete_queue(self, queue_id: UUID, user_id: UUID) -> None:
        """
        Delete a queue. Requires Admin/Owner roles.
        
        Args:
            queue_id: Queue UUID.
            user_id: Requesting user UUID.
        """
        queue = self.get_queue(queue_id, user_id)
        project = self.project_service.get_project(queue.project_id, user_id)
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        self.queue_repo.delete(queue)

    def pause_queue(self, queue_id: UUID, user_id: UUID) -> Queue:
        """
        Pause polling claims on the queue. Requires Admin/Owner roles.
        
        Args:
            queue_id: Queue UUID.
            user_id: Requesting user UUID.
            
        Returns:
            Queue: The paused queue.
        """
        queue = self.get_queue(queue_id, user_id)
        project = self.project_service.get_project(queue.project_id, user_id)
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        queue.is_paused = True
        self.queue_repo.update()
        return queue

    def resume_queue(self, queue_id: UUID, user_id: UUID) -> Queue:
        """
        Resume polling claims on the queue. Requires Admin/Owner roles.
        
        Args:
            queue_id: Queue UUID.
            user_id: Requesting user UUID.
            
        Returns:
            Queue: The resumed queue.
        """
        queue = self.get_queue(queue_id, user_id)
        project = self.project_service.get_project(queue.project_id, user_id)
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        queue.is_paused = False
        self.queue_repo.update()
        return queue

    def configure_retry_policy(
        self,
        queue_id: UUID,
        user_id: UUID,
        retry_type: str,
        max_attempts: int,
        base_delay_seconds: int,
        multiplier: int,
        max_delay_seconds: int
    ) -> RetryPolicy:
        """
        Configure or update the associated retry policy. Requires Admin/Owner roles.
        
        Args:
            queue_id: Queue UUID.
            user_id: Requesting user UUID.
            retry_type: Type of delay curve (fixed, linear, exponential).
            max_attempts: Maximum retry claims before DLQ redirection.
            base_delay_seconds: Base curve wait seconds.
            multiplier: Delay multiplier factor.
            max_delay_seconds: Cap limit for retry delays.
            
        Returns:
            RetryPolicy: The saved retry policy.
        """
        queue = self.get_queue(queue_id, user_id)
        project = self.project_service.get_project(queue.project_id, user_id)
        self.org_service.verify_admin_or_owner_membership(project.organization_id, user_id)

        policy = self.queue_repo.get_retry_policy(queue_id)
        if not policy:
            policy = RetryPolicy(queue_id=queue_id)
            is_new = True
        else:
            is_new = False

        policy.retry_type = retry_type
        policy.max_attempts = max_attempts
        policy.base_delay_seconds = base_delay_seconds
        policy.multiplier = multiplier
        policy.max_delay_seconds = max_delay_seconds

        if is_new:
            policy = self.queue_repo.create_retry_policy(policy)
            queue.retry_policy_id = policy.id
            self.queue_repo.update()
        else:
            policy = self.queue_repo.update_retry_policy(policy)

        return policy

    def get_queue_stats(self, queue_id: UUID, user_id: UUID) -> Dict[str, int]:
        """
        Retrieve queue job status distribution counts. Requires membership.
        
        Args:
            queue_id: Queue UUID.
            user_id: Requesting user UUID.
            
        Returns:
            Dict[str, int]: A map of statuses to counts.
        """
        # Verifies membership via queue lookup
        self.get_queue(queue_id, user_id)

        # Aggregate counts from database
        results = (
            self.queue_repo.db.query(Job.status, func.count(Job.id))
            .filter(Job.queue_id == queue_id)
            .group_by(Job.status)
            .all()
        )
        counts = {status: count for status, count in results}

        # Format stats response guaranteeing representation for typical states
        standard_states = ["queued", "scheduled", "claimed", "running", "completed", "failed", "dead_letter"]
        return {state: counts.get(state, 0) for state in standard_states}
