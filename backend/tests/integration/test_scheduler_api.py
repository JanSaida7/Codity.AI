from fastapi.testclient import TestClient
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.orm import Session
from app.domain.models import Job


def test_scheduler_api_flow(client: TestClient, test_db: Session):
    """Integration test checking trigger routes for scheduled enqueuing and zombie rescues."""

    # 1. Register & Login Owner
    owner_payload = {
        "email": "sched_api_owner@example.com",
        "password": "ownerpassword",
        "full_name": "Scheduler Owner"
    }
    client.post("/auth/register", json=owner_payload)
    owner_token = client.post("/auth/login", json={"email": owner_payload["email"], "password": owner_payload["password"]}).json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # 2. Create Org, Project, Queue
    org_resp = client.post("/organizations", json={"name": "Sched Tenant", "slug": "sched-tenant"}, headers=owner_headers).json()
    org_id = org_resp["id"]
    proj_resp = client.post(f"/projects/organizations/{org_id}/projects", json={"name": "Sched Project", "slug": "sched-proj"}, headers=owner_headers).json()
    project_id = proj_resp["id"]
    queue_resp = client.post(f"/queues/projects/{project_id}", json={"name": "sched-queue", "priority": 1}, headers=owner_headers).json()
    queue_id = queue_resp["id"]

    # 3. Create Scheduled Task Job
    job_resp = client.post(
        f"/jobs/projects/{project_id}/queues/{queue_id}/jobs",
        json={"job_type": "backup-db", "payload": {}, "delay_seconds": 10},
        headers=owner_headers
    ).json()
    job_id = UUID(job_resp["id"])

    # Manually hack available_at in the database to be in the past to trigger enqueue
    db_job = test_db.query(Job).filter(Job.id == job_id).first()
    db_job.available_at = datetime.utcnow() - timedelta(minutes=5)
    test_db.commit()

    # 4. Trigger Scheduler Enqueuer API
    enqueue_resp = client.post("/scheduler/enqueue")
    assert enqueue_resp.status_code == 200
    assert enqueue_resp.json()["enqueued_count"] == 1

    # Verify job is now queued
    job_details = client.get(f"/jobs/{job_id}", headers=owner_headers).json()
    assert job_details["status"] == "queued"

    # 5. Trigger Rescue API
    rescue_resp = client.post("/scheduler/rescue", params={"heartbeat_timeout_seconds": 60})
    assert rescue_resp.status_code == 200
    assert rescue_resp.json()["rescued_count"] == 0
