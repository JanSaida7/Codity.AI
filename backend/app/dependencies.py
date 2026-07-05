"""
Dependency injection setup using FastAPI's Depends system.

This module centralizes the creation and wiring of services, repositories,
and other dependencies used throughout the application.
"""

from typing import Generator

from sqlalchemy.orm import Session
from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.database.engine import SessionLocal
from app.domain.models import User
from app.repositories.user_repository import UserRepository
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.queue_repository import QueueRepository
from app.repositories.job_repository import JobRepository
from app.repositories.worker_repository import WorkerRepository
from app.services.auth_service import AuthService
from app.services.organization_service import OrganizationService
from app.services.project_service import ProjectService
from app.services.queue_service import QueueService
from app.services.job_service import JobService
from app.services.worker_service import WorkerService
from app.services.scheduler_service import SchedulerService
from app.utils.security import decode_token
from app.utils.errors import UnauthorizedError

# Security scheme for JWT authentication
security = HTTPBearer()


def get_db() -> Generator[Session, None, None]:
    """
    Dependency to get a database session.
    
    Yields a session for a request and ensures it's closed afterward.
    
    Yields:
        Session: A SQLAlchemy session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_user_repository(db: Session = Depends(get_db)) -> UserRepository:
    """
    Dependency to get a UserRepository instance.
    """
    return UserRepository(db)


def get_organization_repository(db: Session = Depends(get_db)) -> OrganizationRepository:
    """
    Dependency to get an OrganizationRepository instance.
    """
    return OrganizationRepository(db)


def get_project_repository(db: Session = Depends(get_db)) -> ProjectRepository:
    """
    Dependency to get a ProjectRepository instance.
    """
    return ProjectRepository(db)


def get_queue_repository(db: Session = Depends(get_db)) -> QueueRepository:
    """
    Dependency to get a QueueRepository instance.
    """
    return QueueRepository(db)


def get_job_repository(db: Session = Depends(get_db)) -> JobRepository:
    """
    Dependency to get a JobRepository instance.
    """
    return JobRepository(db)


def get_worker_repository(db: Session = Depends(get_db)) -> WorkerRepository:
    """
    Dependency to get a WorkerRepository instance.
    """
    return WorkerRepository(db)


def get_auth_service(user_repo: UserRepository = Depends(get_user_repository)) -> AuthService:
    """
    Dependency to get an AuthService instance.
    """
    return AuthService(user_repo)


def get_organization_service(
    org_repo: OrganizationRepository = Depends(get_organization_repository),
    user_repo: UserRepository = Depends(get_user_repository),
) -> OrganizationService:
    """
    Dependency to get an OrganizationService instance.
    """
    return OrganizationService(org_repo, user_repo)


def get_project_service(
    project_repo: ProjectRepository = Depends(get_project_repository),
    org_service: OrganizationService = Depends(get_organization_service),
) -> ProjectService:
    """
    Dependency to get a ProjectService instance.
    """
    return ProjectService(project_repo, org_service)


def get_queue_service(
    queue_repo: QueueRepository = Depends(get_queue_repository),
    project_service: ProjectService = Depends(get_project_service),
    org_service: OrganizationService = Depends(get_organization_service),
) -> QueueService:
    """
    Dependency to get a QueueService instance.
    """
    return QueueService(queue_repo, project_service, org_service)


def get_job_service(
    job_repo: JobRepository = Depends(get_job_repository),
    queue_service: QueueService = Depends(get_queue_service),
    project_service: ProjectService = Depends(get_project_service),
    org_service: OrganizationService = Depends(get_organization_service),
) -> JobService:
    """
    Dependency to get a JobService instance.
    """
    return JobService(job_repo, queue_service, project_service, org_service)


def get_worker_service(
    worker_repo: WorkerRepository = Depends(get_worker_repository),
    job_repo: JobRepository = Depends(get_job_repository),
    queue_repo: QueueRepository = Depends(get_queue_repository),
    project_service: ProjectService = Depends(get_project_service),
) -> WorkerService:
    """
    Dependency to get a WorkerService instance.
    """
    return WorkerService(worker_repo, job_repo, queue_repo, project_service)


def get_scheduler_service(
    db: Session = Depends(get_db),
    job_repo: JobRepository = Depends(get_job_repository),
    worker_repo: WorkerRepository = Depends(get_worker_repository),
) -> SchedulerService:
    """
    Dependency to get a SchedulerService instance.
    """
    return SchedulerService(db, job_repo, worker_repo)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    user_repo: UserRepository = Depends(get_user_repository),
) -> User:
    """
    Dependency to extract and validate the current authenticated user from JWT.
    
    Args:
        credentials: HTTP bearer token from the Authorization header.
        user_repo: User repository instance.
        
    Returns:
        User: Decoded and verified User ORM instance from database.
        
    Raises:
        UnauthorizedError: If token is invalid/expired or user doesn't exist.
    """
    token = credentials.credentials
    payload = decode_token(token)

    if payload is None:
        raise UnauthorizedError("Invalid or expired token")

    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("Invalid token structure")

    import uuid
    try:
        user_uuid = uuid.UUID(user_id)
    except ValueError:
        raise UnauthorizedError("Invalid token structure")

    user = user_repo.get_by_id(user_uuid)
    if not user:
        raise UnauthorizedError("User does not exist")

    if not user.is_active:
        raise UnauthorizedError("User account is deactivated")

    return user

