import pytest
import threading
from sqlalchemy.orm import sessionmaker, Session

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
from app.domain.models import User, Job, Worker, Queue


@pytest.mark.concurrency
def test_concurrent_job_claiming(test_db: Session):
    """
    Stress test verifying database row-level locking during concurrent worker claims.
    Ensures no duplicate claims occur when 5 workers claim from 5 ready jobs simultaneously.
    """
    # 1. Setup base records in main thread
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
    owner = User(email="concur_owner@example.com", password_hash="dummy", full_name="Concur Owner")
    user_repo.create(owner)

    org_repo = OrganizationRepository(test_db)
    project_repo = ProjectRepository(test_db)
    queue_repo = QueueRepository(test_db)
    job_repo = JobRepository(test_db)
    worker_repo = WorkerRepository(test_db)

    org_service = OrganizationService(org_repo, user_repo)
    project_service = ProjectService(project_repo, org_service)
    queue_service = QueueService(queue_repo, project_service, org_service)
    job_service = JobService(job_repo, queue_service, project_service, org_service)
    worker_service = WorkerService(worker_repo, job_repo, queue_repo, project_service)

    org = org_service.create_organization("Concur Org", "concur-org", owner.id)
    project = project_service.create_project("Core", "core", org.id, owner.id)
    # Queue with concurrency limit = 10 (ample room for all 5 jobs)
    queue = queue_service.create_queue("default", project.id, owner.id)

    # Pre-populate 5 queued jobs
    jobs = []
    for i in range(5):
        j = job_service.create_job(project.id, queue.id, owner.id, f"task-{i}", {"index": i})
        jobs.append(j)

    # Pre-register 5 workers
    workers = []
    for i in range(5):
        w = worker_service.register_worker(f"concur-worker-{i}", "localhost", f"pid-{i}")
        workers.append(w)

    test_db.commit()

    # Resolve queue.id in the main thread to avoid lazy-loading issues in threads
    queue_id = queue.id

    # Reusable session factory for worker threads
    engine = test_db.get_bind()
    ThreadSession = sessionmaker(bind=engine)

    results = {}
    threads = []
    barrier = threading.Barrier(5)  # Align all 5 threads to start claim query simultaneously

    def worker_claim_action(worker_id, results_dict):
        # Establish isolated thread database session
        session = ThreadSession()
        try:
            # Recreate repositories and service bound to this thread's session
            th_org_repo = OrganizationRepository(session)
            th_user_repo = UserRepository(session)
            th_project_repo = ProjectRepository(session)
            th_queue_repo = QueueRepository(session)
            th_job_repo = JobRepository(session)
            th_worker_repo = WorkerRepository(session)

            th_org_service = OrganizationService(th_org_repo, th_user_repo)
            th_project_service = ProjectService(th_project_repo, th_org_service)
            th_worker_service = WorkerService(th_worker_repo, th_job_repo, th_queue_repo, th_project_service)

            # Wait at barrier to maximize concurrency timing overlap
            barrier.wait()

            # Attempt claim
            claimed_job = th_worker_service.claim_job(worker_id, [queue_id])
            results_dict[worker_id] = claimed_job.id if claimed_job else None
        except Exception as e:
            results_dict[worker_id] = e
        finally:
            session.close()

    # 2. Launch concurrent threads
    for w in workers:
        t = threading.Thread(target=worker_claim_action, args=(w.id, results))
        threads.append(t)
        t.start()

    # Wait for all workers to complete
    for t in threads:
        t.join()

    # 3. Assertions
    # Verify each worker claimed a job and no exception occurred
    claimed_job_ids = []
    for w in workers:
        res = results[w.id]
        assert res is not None, f"Worker {w.id} failed to claim any job"
        assert not isinstance(res, Exception), f"Worker thread encountered error: {res}"
        claimed_job_ids.append(res)

    # Verify every claimed job ID is unique (no duplicate claims!)
    assert len(claimed_job_ids) == 5
    assert len(set(claimed_job_ids)) == 5, "Duplicate job claims detected!"
