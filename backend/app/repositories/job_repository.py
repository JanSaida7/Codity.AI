from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session

from app.domain.models import Job, ScheduledJob
from app.repositories.base import BaseRepository


class JobRepository(BaseRepository[Job]):
    """
    Repository for database operations related to the Job and ScheduledJob models.
    """

    def __init__(self, db: Session):
        """
        Initialize the Job repository.
        
        Args:
            db: The database session.
        """
        super().__init__(model=Job, db=db)

    def create_scheduled_job(self, sched: ScheduledJob) -> ScheduledJob:
        """
        Save a new ScheduledJob mapping in the database.
        
        Args:
            sched: The ScheduledJob instance.
            
        Returns:
            ScheduledJob: The saved ScheduledJob.
        """
        self.db.add(sched)
        self.db.commit()
        self.db.refresh(sched)
        return sched

    def get_scheduled_job(self, job_id: UUID) -> Optional[ScheduledJob]:
        """
        Retrieve the ScheduledJob linked to a specific Job ID.
        
        Args:
            job_id: The Job UUID.
            
        Returns:
            Optional[ScheduledJob]: The ScheduledJob mapping if found.
        """
        return (
            self.db.query(ScheduledJob)
            .filter(ScheduledJob.job_id == job_id)
            .first()
        )

    def list_jobs(
        self,
        project_id: UUID,
        queue_id: Optional[UUID] = None,
        status: Optional[str] = None,
        job_type: Optional[str] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Job]:
        """
        Query and search jobs inside a project with flexible filters and pagination.
        
        Args:
            project_id: The parent project UUID.
            queue_id: Optional filter by queue ID.
            status: Optional filter by job status.
            job_type: Optional filter by job type name.
            limit: Maximum result count.
            offset: Query pagination offset.
            
        Returns:
            List[Job]: The matching jobs list.
        """
        query = self.db.query(self.model).filter(self.model.project_id == project_id)

        if queue_id:
            query = query.filter(self.model.queue_id == queue_id)
        if status:
            query = query.filter(self.model.status == status)
        if job_type:
            query = query.filter(self.model.job_type == job_type)

        # Order by creation date descending to see newest first
        return query.order_by(self.model.created_at.desc()).offset(offset).limit(limit).all()
