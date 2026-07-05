from fastapi.testclient import TestClient


def test_jobs_api_flow(client: TestClient):
    """Integration test checking full job API lifecycles, searches, batches, and cancels."""

    # 1. Register & Login Owner
    owner_payload = {
        "email": "job_api_owner@example.com",
        "password": "ownerpassword",
        "full_name": "Job Owner"
    }
    client.post("/auth/register", json=owner_payload)
    owner_token = client.post("/auth/login", json={"email": owner_payload["email"], "password": owner_payload["password"]}).json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # 2. Create Organization
    org_resp = client.post("/organizations", json={"name": "Jobs Tenant", "slug": "jobs-tenant"}, headers=owner_headers).json()
    org_id = org_resp["id"]

    # 3. Create Project
    proj_resp = client.post(f"/projects/organizations/{org_id}/projects", json={"name": "Scheduler Project", "slug": "scheduler-proj"}, headers=owner_headers).json()
    project_id = proj_resp["id"]

    # 4. Create Queue
    queue_resp = client.post(
        f"/queues/projects/{project_id}",
        json={"name": "standard-queue", "priority": 1, "concurrency_limit": 10},
        headers=owner_headers
    ).json()
    queue_id = queue_resp["id"]

    # 5. Create Immediate Job
    immediate_payload = {
        "job_type": "fetch-data",
        "payload": {"url": "https://api.example.com"}
    }
    response = client.post(
        f"/jobs/projects/{project_id}/queues/{queue_id}/jobs",
        json=immediate_payload,
        headers=owner_headers
    )
    assert response.status_code == 201
    job1 = response.json()
    assert job1["status"] == "queued"
    assert job1["job_type"] == "fetch-data"
    job1_id = job1["id"]

    # 6. Create Delayed Job
    delayed_payload = {
        "job_type": "delayed-report",
        "payload": {},
        "delay_seconds": 120
    }
    response = client.post(
        f"/jobs/projects/{project_id}/queues/{queue_id}/jobs",
        json=delayed_payload,
        headers=owner_headers
    )
    assert response.status_code == 201
    job2 = response.json()
    assert job2["status"] == "scheduled"
    assert job2["scheduled_job"] is not None
    assert job2["scheduled_job"]["schedule_type"] == "delayed"

    # 7. Create Cron Job
    cron_payload = {
        "job_type": "hourly-cleanup",
        "payload": {},
        "cron_expression": "*/15 * * * *"
    }
    response = client.post(
        f"/jobs/projects/{project_id}/queues/{queue_id}/jobs",
        json=cron_payload,
        headers=owner_headers
    )
    assert response.status_code == 201
    job3 = response.json()
    assert job3["status"] == "scheduled"
    assert job3["scheduled_job"]["schedule_type"] == "cron"
    assert job3["scheduled_job"]["cron_expression"] == "*/15 * * * *"
    job3_id = job3["id"]

    # 8. Create Batch Jobs (Bulk)
    batch_payload = {
        "jobs": [
            {"job_type": "bulk-task-1", "payload": {"id": 1}},
            {"job_type": "bulk-task-2", "payload": {"id": 2}}
        ]
    }
    response = client.post(
        f"/jobs/projects/{project_id}/queues/{queue_id}/jobs/batch",
        json=batch_payload,
        headers=owner_headers
    )
    assert response.status_code == 201
    batch_jobs = response.json()
    assert len(batch_jobs) == 2
    assert batch_jobs[0]["status"] == "queued"
    assert batch_jobs[1]["status"] == "queued"

    # 9. List/search Project Jobs with filters
    response = client.get(
        f"/jobs/projects/{project_id}/jobs",
        params={"status": "queued", "limit": 10},
        headers=owner_headers
    )
    assert response.status_code == 200
    queued_jobs = response.json()
    # Should include job1 and the two batch jobs
    assert len(queued_jobs) >= 3

    # 10. Get Job Details by ID
    response = client.get(f"/jobs/{job1_id}", headers=owner_headers)
    assert response.status_code == 200
    assert response.json()["id"] == job1_id

    # 11. Cancel Job
    response = client.post(f"/jobs/{job3_id}/cancel", headers=owner_headers)
    assert response.status_code == 200
    cancelled = response.json()
    assert cancelled["status"] == "cancelled"
    assert cancelled["scheduled_job"]["is_active"] is False
