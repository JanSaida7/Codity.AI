from typing import Generic, TypeVar, Type, Optional, List, Any
from sqlalchemy.orm import Session

from app.domain.models import Base

T = TypeVar("T", bound=Base)


class BaseRepository(Generic[T]):
    """
    Generic base repository providing common database operations.
    """

    def __init__(self, model: Type[T], db: Session):
        """
        Initialize the base repository.
        
        Args:
            model: The SQLAlchemy model class.
            db: The SQLAlchemy database session.
        """
        self.model = model
        self.db = db

    def get_by_id(self, id: Any) -> Optional[T]:
        """
        Fetch a single record by its ID.
        
        Args:
            id: The primary key ID of the record.
            
        Returns:
            Optional[T]: The record if found, None otherwise.
        """
        return self.db.query(self.model).filter(self.model.id == id).first()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[T]:
        """
        Fetch multiple records with offset and limit pagination.
        
        Args:
            skip: Number of records to skip.
            limit: Maximum number of records to return.
            
        Returns:
            List[T]: List of records.
        """
        return self.db.query(self.model).offset(skip).limit(limit).all()

    def create(self, obj: T) -> T:
        """
        Insert a new record into the database.
        
        Args:
            obj: The model instance to insert.
            
        Returns:
            T: The inserted model instance with populated fields (e.g. ID).
        """
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def update(self) -> None:
        """
        Commit any pending changes in the session.
        """
        self.db.commit()

    def delete(self, obj: T) -> None:
        """
        Delete a record from the database.
        
        Args:
            obj: The model instance to delete.
        """
        self.db.delete(obj)
        self.db.commit()
