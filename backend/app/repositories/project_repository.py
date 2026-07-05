from typing import Optional, List
from uuid import UUID
from sqlalchemy.orm import Session

from app.domain.models import Project
from app.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    """
    Repository for database operations related to the Project model.
    """

    def __init__(self, db: Session):
        """
        Initialize the Project repository.
        
        Args:
            db: The database session.
        """
        super().__init__(model=Project, db=db)

    def get_by_slug(self, org_id: UUID, slug: str) -> Optional[Project]:
        """
        Retrieve a project by its slug within a specific organization.
        
        Args:
            org_id: The organization UUID.
            slug: The project slug.
            
        Returns:
            Optional[Project]: The Project instance if found, None otherwise.
        """
        return (
            self.db.query(self.model)
            .filter(
                self.model.organization_id == org_id,
                self.model.slug == slug
            )
            .first()
        )

    def get_by_org_id(self, org_id: UUID) -> List[Project]:
        """
        Retrieve all projects belonging to an organization.
        
        Args:
            org_id: The organization UUID.
            
        Returns:
            List[Project]: List of projects.
        """
        return (
            self.db.query(self.model)
            .filter(self.model.organization_id == org_id)
            .all()
        )
