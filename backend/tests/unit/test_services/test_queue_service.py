import pytest
from sqlalchemy.orm import Session

from app.services.organization_service import OrganizationService
from app.services.project_service import ProjectService
from app.services.queue_service import QueueService
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.queue_repository import QueueRepository
from app.repositories.user_repository import UserRepository
from app.utils.errors import ConflictError, ForbiddenError, NotFoundError
from app.domain.models import User, Job


@pytest.fixture
def services(test_db: Session) -> dict:
    """Fixture to provide Org, Project, and Queue services."""
    org_repo = OrganizationRepository(test_db)
    user_repo = UserRepository(test_db)
    project_repo = ProjectRepository(test_db)
    queue_repo = QueueRepository(test_db)
    
    org_service = OrganizationService(org_repo, user_repo)
    project_service = ProjectService(project_repo, org_service)
    queue_service = QueueService(queue_repo, project_service, org_service)
    
    return {
        "org": org_service,
        "project": project_service,
        "queue": queue_service
    }


@pytest.fixture
def test_users(test_db: Session) -> dict:
    """Create test users, clean database to ensure isolation."""
    from app.domain.models import Organization, OrganizationMember, Project, Queue, RetryPolicy, User
    test_db.query(OrganizationMember).delete()
    test_db.query(RetryPolicy).delete()
    test_db.query(Queue).delete()
    test_db.query(Project).delete()
    test_db.query(Organization).delete()
    test_db.query(User).delete()
    test_db.commit()
    user_repo = UserRepository(test_db)
    u1 = User(email="owner@example.com", password_hash="dummy", full_name="Owner User")
    u2 = User(email="member@example.com", password_hash="dummy", full_name="Member User")
    
    user_repo.create(u1)
    user_repo.create(u2)
    return {"owner": u1, "member": u2}


def test_create_queue_default_policy(services: dict, test_db: Session, test_users: dict):
    """Test successful queue creation with a default retry policy."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Queue Org", slug="queue-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Platform", slug="platform", org_id=org.id, user_id=owner.id)

    queue = queue_service.create_queue(
        name="email-delivery",
        project_id=project.id,
        user_id=owner.id,
        priority=5,
        concurrency_limit=15
    )

    assert queue.id is not None
    assert queue.name == "email-delivery"
    assert queue.priority == 5
    assert queue.concurrency_limit == 15
    assert queue.is_paused is False

    # Check default retry policy
    policy = queue_service.queue_repo.get_retry_policy(queue.id)
    assert policy is not None
    assert policy.retry_type == "fixed"
    assert policy.max_attempts == 3
    assert policy.base_delay_seconds == 60


def test_create_queue_custom_policy(services: dict, test_db: Session, test_users: dict):
    """Test creating a queue with a custom retry policy."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Queue Org", slug="queue-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Platform", slug="platform", org_id=org.id, user_id=owner.id)

    custom_retry = {
        "retry_type": "exponential",
        "max_attempts": 5,
        "base_delay_seconds": 10,
        "multiplier": 3,
        "max_delay_seconds": 600
    }

    queue = queue_service.create_queue(
        name="video-render",
        project_id=project.id,
        user_id=owner.id,
        retry_policy_data=custom_retry
    )

    policy = queue_service.queue_repo.get_retry_policy(queue.id)
    assert policy.retry_type == "exponential"
    assert policy.max_attempts == 5
    assert policy.base_delay_seconds == 10
    assert policy.multiplier == 3
    assert policy.max_delay_seconds == 600


def test_create_queue_duplicate_name(services: dict, test_db: Session, test_users: dict):
    """Test queue name uniqueness within the same project."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Queue Org", slug="queue-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Platform", slug="platform", org_id=org.id, user_id=owner.id)

    queue_service.create_queue(name="duplicate-q", project_id=project.id, user_id=owner.id)

    with pytest.raises(ConflictError):
        queue_service.create_queue(name="duplicate-q", project_id=project.id, user_id=owner.id)


def test_pause_resume_queue(services: dict, test_db: Session, test_users: dict):
    """Test pausing and resuming the queue execution claims state."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Queue Org", slug="queue-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Platform", slug="platform", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="toggle-q", project_id=project.id, user_id=owner.id)

    assert queue.is_paused is False

    # Pause
    paused = queue_service.pause_queue(queue.id, owner.id)
    assert paused.is_paused is True

    # Resume
    resumed = queue_service.resume_queue(queue.id, owner.id)
    assert resumed.is_paused is False


def test_queue_stats(services: dict, test_db: Session, test_users: dict):
    """Test retrieving job lifecycle stats from the queue."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Queue Org", slug="queue-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Platform", slug="platform", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="stats-q", project_id=project.id, user_id=owner.id)

    # Insert dummy jobs with specific statuses
    job1 = Job(project_id=project.id, queue_id=queue.id, job_type="test", status="queued")
    job2 = Job(project_id=project.id, queue_id=queue.id, job_type="test", status="queued")
    job3 = Job(project_id=project.id, queue_id=queue.id, job_type="test", status="running")
    job4 = Job(project_id=project.id, queue_id=queue.id, job_type="test", status="completed")

    test_db.add_all([job1, job2, job3, job4])
    test_db.commit()

    stats = queue_service.get_queue_stats(queue.id, owner.id)
    assert stats["queued"] == 2
    assert stats["running"] == 1
    assert stats["completed"] == 1
    assert stats["failed"] == 0
