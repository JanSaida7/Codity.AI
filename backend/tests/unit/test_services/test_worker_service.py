import pytest
import concurrent.futures
from datetime import datetime, timedelta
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
from app.utils.errors import ValidationError, NotFoundError, ConflictError
from app.domain.models import User, Job, Worker, Queue, ScheduledJob, DeadLetterQueue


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
    u1 = User(email="worker_owner@example.com", password_hash="dummy", full_name="Worker Owner")
    user_repo.create(u1)
    return {"owner": u1}


def test_worker_registration_and_heartbeat(services: dict, test_db: Session, test_users: dict):
    """Test registering a worker and sending liveness heartbeats."""
    worker_service = services["worker"]

    worker = worker_service.register_worker(
        worker_name="node-1",
        host_name="host-prod-1",
        pid_or_instance_id="pid-1234"
    )

    assert worker.id is not None
    assert worker.status == "active"

    hb = worker_service.send_heartbeat(
        worker_id=worker.id,
        cpu_usage=25,
        memory_usage=60,
        active_job_count=2,
        queue_snapshot={"default": 5}
    )

    assert hb.id is not None
    assert hb.cpu_usage == 25
    assert hb.active_job_count == 2


def test_concurrency_limit_enforced(services: dict, test_db: Session, test_users: dict):
    """Test that a worker cannot claim a job if the queue concurrency limit is reached."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    worker_service = services["worker"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    
    # Set concurrency limit to 1
    queue = queue_service.create_queue(name="slow-lane", project_id=project.id, user_id=owner.id)
    queue.concurrency_limit = 1
    test_db.commit()

    # Create two jobs
    job1 = job_service.create_job(project.id, queue.id, owner.id, "heavy-task", {})
    job2 = job_service.create_job(project.id, queue.id, owner.id, "heavy-task", {})

    worker = worker_service.register_worker("w-1", "host", "pid")

    # Claim job 1
    claimed1 = worker_service.claim_job(worker.id, [queue.id])
    assert claimed1 is not None
    assert claimed1.id == job1.id
    assert claimed1.status == "claimed"

    # Try to claim job 2 (should be blocked due to concurrency limit)
    claimed2 = worker_service.claim_job(worker.id, [queue.id])
    assert claimed2 is None


def test_exponential_backoff_retry(services: dict, test_db: Session, test_users: dict):
    """Test job execution failures and retry backoff delay calculations."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    worker_service = services["worker"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    
    # Default queue has fixed retry base delay 60
    queue = queue_service.create_queue(name="retry-lane", project_id=project.id, user_id=owner.id)
    
    # Update retry policy to exponential (base=10s, mult=2, max=60s)
    queue_service.configure_retry_policy(
        queue_id=queue.id,
        user_id=owner.id,
        retry_type="exponential",
        max_attempts=3,
        base_delay_seconds=10,
        multiplier=2,
        max_delay_seconds=60
    )

    job = job_service.create_job(project.id, queue.id, owner.id, "flaky-task", {})
    worker = worker_service.register_worker("w-1", "host", "pid")

    # Claim 1st attempt
    claimed = worker_service.claim_job(worker.id, [queue.id])
    assert claimed.attempts == 1

    # Start and Fail 1st attempt
    worker_service.start_execution(job.id, worker.id, 1)
    failed_ex = worker_service.fail_execution(job.id, worker.id, 1, "Connection refused")
    
    assert failed_ex.status == "retried"
    assert job.status == "scheduled"
    # Delay should be 10 seconds (attempt 1 -> base * mult^(1-1) = 10 * 1 = 10)
    diff = (job.available_at - datetime.utcnow()).total_seconds()
    assert 5 < diff < 15

    # Claim 2nd attempt (mock queued available date to allow claim)
    job.status = "queued"
    job.available_at = datetime.utcnow() - timedelta(seconds=1)
    test_db.commit()

    claimed2 = worker_service.claim_job(worker.id, [queue.id])
    assert claimed2.attempts == 2

    # Start and Fail 2nd attempt
    worker_service.start_execution(job.id, worker.id, 2)
    failed_ex2 = worker_service.fail_execution(job.id, worker.id, 2, "Timeout")

    # Delay should be 20 seconds (attempt 2 -> 10 * 2^1 = 20)
    diff2 = (job.available_at - datetime.utcnow()).total_seconds()
    assert 15 < diff2 < 25


def test_dead_letter_queue_redirect(services: dict, test_db: Session, test_users: dict):
    """Test job redirection to DLQ after exhausting retry attempts."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    worker_service = services["worker"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="standard-lane", project_id=project.id, user_id=owner.id)
    
    # Limit max attempts to 1
    queue_service.configure_retry_policy(
        queue_id=queue.id,
        user_id=owner.id,
        retry_type="fixed",
        max_attempts=1,
        base_delay_seconds=5,
        multiplier=2,
        max_delay_seconds=3600
    )

    job = job_service.create_job(project.id, queue.id, owner.id, "doomed-task", {"data": 123})
    worker = worker_service.register_worker("w-1", "host", "pid")

    # Claim & execute
    worker_service.claim_job(worker.id, [queue.id])
    worker_service.start_execution(job.id, worker.id, 1)
    failed_ex = worker_service.fail_execution(job.id, worker.id, 1, "Fatal Database Crash")

    assert failed_ex.status == "failed"
    assert job.status == "failed"

    # DLQ Record assertion
    dlq = test_db.query(DeadLetterQueue).filter(DeadLetterQueue.job_id == job.id).first()
    assert dlq is not None
    assert dlq.failure_reason == "Fatal Database Crash"
    assert dlq.payload_snapshot["data"] == 123
    assert dlq.retry_count == 1


def test_cron_job_completion_rescheduling(services: dict, test_db: Session, test_users: dict):
    """Test completing a cron job reschedules the job instead of archiving it."""
    org_service = services["org"]
    project_service = services["project"]
    queue_service = services["queue"]
    job_service = services["job"]
    worker_service = services["worker"]
    owner = test_users["owner"]

    org = org_service.create_organization(name="Job Org", slug="job-org", owner_user_id=owner.id)
    project = project_service.create_project(name="Core", slug="core", org_id=org.id, user_id=owner.id)
    queue = queue_service.create_queue(name="default", project_id=project.id, user_id=owner.id)

    # Hourly job
    job = job_service.create_job(
        project_id=project.id,
        queue_id=queue.id,
        user_id=owner.id,
        job_type="hourly-cron",
        payload={},
        cron_expression="0 * * * *"
    )

    # Force status to queued so worker can claim
    job.status = "queued"
    test_db.commit()

    worker = worker_service.register_worker("w-1", "host", "pid")

    # Claim & Start
    worker_service.claim_job(worker.id, [queue.id])
    worker_service.start_execution(job.id, worker.id, 1)

    # Complete
    completed_ex = worker_service.complete_execution(job.id, worker.id, 1, duration_ms=150)

    assert completed_ex.status == "succeeded"
    assert job.status == "scheduled"  # Rescheduled!
    assert job.attempts == 0
    assert job.claimed_by_worker_id is None
    assert job.available_at.minute == 0

    # ScheduledJob details
    sched = job_service.job_repo.get_scheduled_job(job.id)
    assert sched is not None
    assert sched.is_active is True
    assert sched.run_at == job.available_at
