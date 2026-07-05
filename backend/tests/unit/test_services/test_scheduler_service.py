import pytest
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.services.organization_service import OrganizationService
from app.services.project_service import ProjectService
from app.services.queue_service import QueueService
from app.services.job_service import JobService
from app.services.worker_service import WorkerService
from app.services.scheduler_service import SchedulerService
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.project_repository import ProjectRepository
from app.repositories.queue_repository import QueueRepository
from app.repositories.job_repository import JobRepository
from app.repositories.user_repository import UserRepository
from app.repositories.worker_repository import WorkerRepository
from app.domain.models import User, Job, Worker, Queue, DeadLetterQueue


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
    scheduler_service = SchedulerService(test_db, job_repo, worker_repo)
    
    return {
        "org": org_service,
        "project": project_service,
        "queue": queue_service,
        "job": job_service,
        "worker": worker_service,
        "scheduler": scheduler_service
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
    u1 = User(email="scheduler_owner@example.com", password_hash="dummy", full_name="Scheduler Owner")
    user_repo.create(u1)
    return {"owner": u1}


def test_enqueue_ready_scheduled_jobs(services: dict, test_db: Session, test_users: dict):
    """Test enqueuing scheduled jobs that have reached their target execution time."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    scheduler_service = services["scheduler"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    # 1. Job ready to run (available_at in the past)
    job_ready = job_service.create_job(
        project_id=project.id,
        queue_id=queue.id,
        user_id=owner.id,
        job_type="task-ready",
        payload={},
        delay_seconds=0
    )
    job_ready.status = "scheduled"
    job_ready.available_at = datetime.utcnow() - timedelta(minutes=5)

    # 2. Job NOT ready to run (available_at in the future)
    job_future = job_service.create_job(
        project_id=project.id,
        queue_id=queue.id,
        user_id=owner.id,
        job_type="task-future",
        payload={},
        delay_seconds=600
    )
    test_db.commit()

    # Trigger enqueuer
    count = scheduler_service.enqueue_ready_jobs()
    assert count == 1

    # Reload jobs from DB
    test_db.refresh(job_ready)
    test_db.refresh(job_future)

    assert job_ready.status == "queued"
    assert job_future.status == "scheduled"


def test_rescue_zombie_jobs_under_retry_limit(services: dict, test_db: Session, test_users: dict):
    """Test enqueued/running jobs are returned to the queue if the claiming worker crashes."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    worker_service = services["worker"]
    scheduler_service = services["scheduler"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    # Set retry limits
    queue_service.configure_retry_policy(queue.id, owner.id, "fixed", 3, 60, 2, 3600)

    job = job_service.create_job(project.id, queue.id, owner.id, "some-task", {})
    worker = worker_service.register_worker("worker-1", "host", "pid")

    # Claim job
    worker_service.claim_job(worker.id, [queue.id])
    assert job.attempts == 1
    assert job.status == "claimed"

    # Make worker "dead" (simulate missing heartbeats)
    worker.last_seen_at = datetime.utcnow() - timedelta(minutes=10)
    test_db.commit()

    # Trigger rescue
    rescued_count = scheduler_service.rescue_zombie_jobs(heartbeat_timeout_seconds=300)
    assert rescued_count == 1

    test_db.refresh(job)
    test_db.refresh(worker)

    assert worker.status == "dead"
    assert job.status == "queued"  # Returned back to queue
    assert job.claimed_by_worker_id is None


def test_rescue_zombie_jobs_exhausted_retry_limit(services: dict, test_db: Session, test_users: dict):
    """Test enqueued/running jobs are moved to DLQ if worker dies and retries are exhausted."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    worker_service = services["worker"]
    scheduler_service = services["scheduler"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    # Retry policy limit is 2
    queue_service.configure_retry_policy(queue.id, owner.id, "fixed", 2, 60, 2, 3600)

    job = job_service.create_job(project.id, queue.id, owner.id, "doomed-task", {"file": "report.pdf"})
    worker = worker_service.register_worker("worker-1", "host", "pid")

    # Simulate 2 execution attempts
    job.attempts = 2
    job.status = "running"
    job.claimed_by_worker_id = worker.id
    worker.last_seen_at = datetime.utcnow() - timedelta(minutes=10)
    test_db.commit()

    # Trigger rescue
    rescued_count = scheduler_service.rescue_zombie_jobs(heartbeat_timeout_seconds=300)
    assert rescued_count == 1

    test_db.refresh(job)
    
    assert job.status == "failed"

    # Verify DLQ relocation
    dlq = test_db.query(DeadLetterQueue).filter(DeadLetterQueue.job_id == job.id).first()
    assert dlq is not None
    assert dlq.failure_reason == "Worker node lost liveness connection"
    assert dlq.payload_snapshot["file"] == "report.pdf"
