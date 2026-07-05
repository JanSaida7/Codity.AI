from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session

from app.domain.models import Queue, RetryPolicy
from app.repositories.base import BaseRepository


class QueueRepository(BaseRepository[Queue]):
    """
    Repository for database operations related to Queue and RetryPolicy models.
    """

    def __init__(self, db: Session):
        """
        Initialize the Queue repository.
        
        Args:
            db: The database session.
        """
        super().__init__(model=Queue, db=db)

    def get_by_name(self, project_id: UUID, name: str) -> Optional[Queue]:
        """
        Retrieve a queue by its name inside a specific project.
        
        Args:
            project_id: The project UUID.
            name: The queue name.
            
        Returns:
            Optional[Queue]: The Queue if found, None otherwise.
        """
        return (
            self.db.query(self.model)
            .filter(
                self.model.project_id == project_id,
                self.model.name == name
            )
            .first()
        )

    def get_project_queues(self, project_id: UUID) -> List[Queue]:
        """
        Retrieve all queues belonging to a project.
        
        Args:
            project_id: The project UUID.
            
        Returns:
            List[Queue]: List of queues.
        """
        return (
            self.db.query(self.model)
            .filter(self.model.project_id == project_id)
            .all()
        )

    def get_retry_policy(self, queue_id: UUID) -> Optional[RetryPolicy]:
        """
        Retrieve the retry policy configured for a specific queue.
        
        Args:
            queue_id: The queue UUID.
            
        Returns:
            Optional[RetryPolicy]: The RetryPolicy if found, None otherwise.
        """
        return (
            self.db.query(RetryPolicy)
            .filter(RetryPolicy.queue_id == queue_id)
            .first()
        )

    def create_retry_policy(self, policy: RetryPolicy) -> RetryPolicy:
        """
        Save a new retry policy to the database.
        
        Args:
            policy: The RetryPolicy instance.
            
        Returns:
            RetryPolicy: The created RetryPolicy.
        """
        self.db.add(policy)
        self.db.commit()
        self.db.refresh(policy)
        return policy

    def update_retry_policy(self, policy: RetryPolicy) -> RetryPolicy:
        """
        Update an existing retry policy in the database.
        
        Args:
            policy: The RetryPolicy instance.
            
        Returns:
            RetryPolicy: The updated RetryPolicy.
        """
        self.db.commit()
        self.db.refresh(policy)
        return policy
