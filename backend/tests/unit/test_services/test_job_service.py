import pytest
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.services.organization_service import OrganizationService
from app.services.project_service import ProjectService
from app.services.queue_service import QueueService
from app.services.job_service import JobService
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.queue_repository import QueueRepository
from app.repositories.job_repository import JobRepository
from app.repositories.user_repository import UserRepository
from app.utils.errors import ConflictError, ForbiddenError, ValidationError
from app.domain.models import User, Job


@pytest.fixture
def services(test_db: Session) -> dict:
    """Fixture to provide Org, Project, Queue, and Job services."""
    org_repo = OrganizationRepository(test_db)
    user_repo = UserRepository(test_db)
    project_repo = ProjectRepository(test_db)
    queue_repo = QueueRepository(test_db)
    job_repo = JobRepository(test_db)
    
    org_service = OrganizationService(org_repo, user_repo)
    project_service = ProjectService(project_repo, org_service)
    queue_service = QueueService(queue_repo, project_service, org_service)
    job_service = JobService(job_repo, queue_service, project_service, org_service)
    
    return {
        "org": org_service,
        "project": project_service,
        "queue": queue_service,
        "job": job_service
    }


@pytest.fixture
def test_users(test_db: Session) -> dict:
    """Create test users, clean database to ensure isolation."""
    from app.domain.models import Organization, OrganizationMember, Project, Queue, RetryPolicy, User, Job, ScheduledJob
    test_db.query(OrganizationMember).delete()
    test_db.query(RetryPolicy).delete()
    test_db.query(Queue).delete()
    test_db.query(Project).delete()
    test_db.query(Organization).delete()
    test_db.query(ScheduledJob).delete()
    test_db.query(Job).delete()
    test_db.query(User).delete()
    test_db.commit()

    user_repo = UserRepository(test_db)
    u1 = User(email="owner@example.com", password_hash="dummy", full_name="Owner User")
    user_repo.create(u1)
    return {"owner": u1}


def test_create_immediate_job(services: dict, test_db: Session, test_users: dict):
    """Test creating an immediate execution job."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    job = job_service.create_job(
        project_id=project.id,
        queue_id=queue.id,
        user_id=owner.id,
        job_type="send-email",
        payload={"to": "test@example.com", "subject": "Hello"},
        priority=2
    )

    assert job.id is not None
    assert job.status == "queued"
    assert job.job_type == "send-email"
    assert job.payload["to"] == "test@example.com"
    assert job.priority == 2
    assert (datetime.utcnow() - job.available_at).total_seconds() < 5


def test_create_delayed_job(services: dict, test_db: Session, test_users: dict):
    """Test creating a delayed execution job."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    job = job_service.create_job(
        project_id=project.id,
        queue_id=queue.id,
        user_id=owner.id,
        job_type="delayed-task",
        payload={},
        delay_seconds=300
    )

    assert job.status == "scheduled"
    # available_at should be roughly 300 seconds ahead
    diff = (job.available_at - datetime.utcnow()).total_seconds()
    assert 295 < diff < 305

    # Check ScheduledJob record
    sched = job_service.job_repo.get_scheduled_job(job.id)
    assert sched is not None
    assert sched.schedule_type == "delayed"
    assert sched.is_active is True


def test_create_cron_job_success(services: dict, test_db: Session, test_users: dict):
    """Test creating a recurring cron job and calculating next runtime."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    # Every hour at minute 0 (e.g. 0 * * * *)
    job = job_service.create_job(
        project_id=project.id,
        queue_id=queue.id,
        user_id=owner.id,
        job_type="hourly-cleanup",
        payload={},
        cron_expression="0 * * * *"
    )

    assert job.status == "scheduled"
    assert job.available_at.minute == 0

    sched = job_service.job_repo.get_scheduled_job(job.id)
    assert sched is not None
    assert sched.schedule_type == "cron"
    assert sched.cron_expression == "0 * * * *"


def test_create_cron_job_invalid(services: dict, test_db: Session, test_users: dict):
    """Test creating a cron job with a malformed expression fails."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    with pytest.raises(ValidationError):
        job_service.create_job(
            project_id=project.id,
            queue_id=queue.id,
            user_id=owner.id,
            job_type="hourly-cleanup",
            payload={},
            cron_expression="invalid cron expression"
        )


def test_cancel_job(services: dict, test_db: Session, test_users: dict):
    """Test cancelling a pending job successfully."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    job = job_service.create_job(
        project_id=project.id,
        queue_id=queue.id,
        user_id=owner.id,
        job_type="cancel-me",
        payload={}
    )

    cancelled = job_service.cancel_job(job.id, owner.id)
    assert cancelled.status == "cancelled"


def test_cancel_job_invalid_state(services: dict, test_db: Session, test_users: dict):
    """Test cancelling a completed job fails with ConflictError."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    job = job_service.create_job(
        project_id=project.id,
        queue_id=queue.id,
        user_id=owner.id,
        job_type="completed-task",
        payload={}
    )

    # Set status manually to completed
    job.status = "completed"
    test_db.commit()

    with pytest.raises(ConflictError):
        job_service.cancel_job(job.id, owner.id)
