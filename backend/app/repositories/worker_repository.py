from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session

from app.domain.models import Worker, WorkerHeartbeat, JobExecution, DeadLetterQueue
from app.repositories.base import BaseRepository


class WorkerRepository(BaseRepository[Worker]):
    """
    Repository for database operations related to background Workers, Heartbeats, Executions, and DLQ.
    """

    def __init__(self, db: Session):
        """
        Initialize the Worker repository.
        
        Args:
            db: The database session.
        """
        super().__init__(model=Worker, db=db)

    def create_heartbeat(self, hb: WorkerHeartbeat) -> WorkerHeartbeat:
        """
        Save a new worker health/load heartbeat entry.
        
        Args:
            hb: The WorkerHeartbeat instance.
            
        Returns:
            WorkerHeartbeat: The saved heartbeat record.
        """
        self.db.add(hb)
        self.db.commit()
        self.db.refresh(hb)
        return hb

    def create_job_execution(self, ex: JobExecution) -> JobExecution:
        """
        Save a new job execution attempt tracking record.
        
        Args:
            ex: The JobExecution instance.
            
        Returns:
            JobExecution: The saved job execution record.
        """
        self.db.add(ex)
        self.db.commit()
        self.db.refresh(ex)
        return ex

    def get_job_execution(self, job_id: UUID, attempt_number: int) -> Optional[JobExecution]:
        """
        Retrieve a specific job execution record by job ID and attempt number.
        
        Args:
            job_id: The job UUID.
            attempt_number: The execution attempt number.
            
        Returns:
            Optional[JobExecution]: The execution record if found.
        """
        return (
            self.db.query(JobExecution)
            .filter(
                JobExecution.job_id == job_id,
                JobExecution.attempt_number == attempt_number
            )
            .first()
        )

    def create_dead_letter(self, dlq: DeadLetterQueue) -> DeadLetterQueue:
        """
        Redirect a permanently failed job to the Dead Letter Queue.
        
        Args:
            dlq: The DeadLetterQueue instance.
            
        Returns:
            DeadLetterQueue: The saved DLQ record.
        """
        self.db.add(dlq)
        self.db.commit()
        self.db.refresh(dlq)
        return dlq

    def get_active_workers(self) -> List[Worker]:
        """
        List all workers registered with 'active' status.
        
        Returns:
            List[Worker]: The active workers list.
        """
        return self.db.query(self.model).filter(self.model.status == "active").all()
