"""
Database session management.

Provides utilities for managing database sessions and transactions.
"""

from contextlib import contextmanager
from typing import Generator

from sqlalchemy.orm import Session

from app.database.engine import SessionLocal


@contextmanager
def get_db_session() -> Generator[Session, None, None]:
    """
    Context manager for database sessions.
    
    Ensures the session is properly closed after use.
    
    Yields:
        Session: A SQLAlchemy session.
        
    Example:
        with get_db_session() as session:
            user = session.query(User).first()
    """
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
