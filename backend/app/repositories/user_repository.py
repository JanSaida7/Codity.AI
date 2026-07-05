from typing import Optional
from sqlalchemy.orm import Session

from app.domain.models import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """
    Repository for database operations related to the User model.
    """

    def __init__(self, db: Session):
        """
        Initialize the User repository.
        
        Args:
            db: The database session.
        """
        super().__init__(model=User, db=db)

    def get_by_email(self, email: str) -> Optional[User]:
        """
        Retrieve a user by their email address.
        
        Args:
            email: The email address to look up.
            
        Returns:
            Optional[User]: The user instance if found, None otherwise.
        """
        return self.db.query(self.model).filter(self.model.email == email).first()
