import pytest
from sqlalchemy.orm import Session

from app.services.organization_service import OrganizationService
from app.services.project_service import ProjectService
from app.services.queue_service import QueueService
from app.services.job_service import JobService
from app.services.worker_service import WorkerService
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.queue_repository import QueueRepository
from app.repositories.job_repository import JobRepository
from app.repositories.user_repository import UserRepository
from app.repositories.worker_repository import WorkerRepository
from app.utils.errors import ForbiddenError, NotFoundError
from app.domain.models import User, Job, Queue, DeadLetterQueue


@pytest.fixture
def services(test_db: Session) -> dict:
    """Fixture to provide services."""
    org_repo = OrganizationRepository(test_db)
    user_repo = UserRepository(test_db)
    project_repo = ProjectRepository(test_db)
    queue_repo = QueueRepository(test_db)
    job_repo = JobRepository(test_db)
    worker_repo = WorkerRepository(test_db)
    
    org_service = OrganizationService(org_repo, user_repo)
    project_service = ProjectService(project_repo, org_service)
    queue_service = QueueService(queue_repo, project_service, org_service)
    job_service = JobService(job_repo, queue_service, project_service, org_service)
    worker_service = WorkerService(worker_repo, job_repo, queue_repo, project_service)
    
    return {
        "org": org_service,
        "project": project_service,
        "queue": queue_service,
        "job": job_service,
        "worker": worker_service
    }


@pytest.fixture
def test_users(test_db: Session) -> dict:
    """Clean database and create test users."""
    from app.domain.models import Organization, OrganizationMember, Project, Queue, RetryPolicy, User, Job, ScheduledJob, Worker, WorkerHeartbeat, JobExecution, DeadLetterQueue
    test_db.query(OrganizationMember).delete()
    test_db.query(RetryPolicy).delete()
    test_db.query(Queue).delete()
    test_db.query(Project).delete()
    test_db.query(Organization).delete()
    test_db.query(ScheduledJob).delete()
    test_db.query(DeadLetterQueue).delete()
    test_db.query(JobExecution).delete()
    test_db.query(Job).delete()
    test_db.query(WorkerHeartbeat).delete()
    test_db.query(Worker).delete()
    test_db.query(User).delete()
    test_db.commit()

    user_repo = UserRepository(test_db)
    u1 = User(email="dlq_owner@example.com", password_hash="dummy", full_name="DLQ Owner")
    u2 = User(email="dlq_member@example.com", password_hash="dummy", full_name="DLQ Member")
    user_repo.create(u1)
    user_repo.create(u2)
    return {"owner": u1, "member": u2}


def test_manual_retry_dlq_job(services: dict, test_db: Session, test_users: dict):
    """Test manual resubmission/retry of a dead lettered job by an authorized user."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    worker_service = services["worker"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="DLQ Org", slug="dlq-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    job = job_service.create_job(project.id, queue.id, owner.id, "error-task", {})
    job.status = "failed"
    test_db.commit()

    # Place in DLQ
    dlq = DeadLetterQueue(
        job_id=job.id,
        failure_reason="Permanent test crash",
        payload_snapshot=job.payload,
        retry_count=3
    )
    test_db.add(dlq)
    test_db.commit()

    # Retry job
    retried_job = worker_service.retry_dlq_job(dlq.id, owner.id)
    
    assert retried_job.status == "queued"
    assert retried_job.attempts == 0
    assert retried_job.available_at is not None

    # DLQ record should be deleted
    dlq_check = test_db.query(DeadLetterQueue).filter(DeadLetterQueue.id == dlq.id).first()
    assert dlq_check is None


def test_manual_retry_dlq_job_unauthorized(services: dict, test_db: Session, test_users: dict):
    """Test manual retry of a dead lettered job by an unauthorized organization member fails."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    worker_service = services["worker"]
    owner = test_users["owner"]
    member = test_users["member"]

    org = org_service.create_organization(name="DLQ Org", slug="dlq-org", owner_user_id=owner.id)
    org_service.add_organization_member(org_id=org.id, current_user_id=owner.id, email=member.email, role="member")

    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    job = job_service.create_job(project.id, queue.id, owner.id, "error-task", {})
    job.status = "failed"
    test_db.commit()

    # Place in DLQ
    dlq = DeadLetterQueue(
        job_id=job.id,
        failure_reason="Permanent test crash",
        payload_snapshot=job.payload,
        retry_count=3
    )
    test_db.add(dlq)
    test_db.commit()

    # Try retrying as regular member (should fail with ForbiddenError)
    with pytest.raises(ForbiddenError):
        worker_service.retry_dlq_job(dlq.id, member.id)


def test_purge_dlq_job(services: dict, test_db: Session, test_users: dict):
    """Test manual purge/deletion of a job from the DLQ view."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    worker_service = services["worker"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="DLQ Org", slug="dlq-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    job = job_service.create_job(project.id, queue.id, owner.id, "purge-task", {})
    job.status = "failed"
    test_db.commit()

    # Place in DLQ
    dlq = DeadLetterQueue(
        job_id=job.id,
        failure_reason="Purge test",
        payload_snapshot=job.payload,
        retry_count=2
    )
    test_db.add(dlq)
    test_db.commit()

    # Purge job
    worker_service.purge_dlq_job(dlq.id, owner.id)

    # DLQ record should be deleted
    dlq_check = test_db.query(DeadLetterQueue).filter(DeadLetterQueue.id == dlq.id).first()
    assert dlq_check is None
