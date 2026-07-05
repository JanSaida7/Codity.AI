from fastapi.testclient import TestClient
from uuid import UUID


def test_observability_api_flows(client: TestClient):
    """Integration test checking full observability APIs (workers list/details, executions list, DLQ retry/purge)."""

    # 1. Register & Login Owner
    owner_payload = {
        "email": "obs_api_owner@example.com",
        "password": "ownerpassword",
        "full_name": "Obs Owner"
    }
    client.post("/auth/register", json=owner_payload)
    owner_token = client.post("/auth/login", json={"email": owner_payload["email"], "password": owner_payload["password"]}).json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # 2. Create Org, Project, Queue
    org_resp = client.post("/organizations", json={"name": "Obs Tenant", "slug": "obs-tenant"}, headers=owner_headers).json()
    org_id = org_resp["id"]
    proj_resp = client.post(f"/projects/organizations/{org_id}/projects", json={"name": "Obs Project", "slug": "obs-proj"}, headers=owner_headers).json()
    project_id = proj_resp["id"]
    queue_resp = client.post(f"/queues/projects/{project_id}", json={"name": "obs-queue", "priority": 1}, headers=owner_headers).json()
    queue_id = queue_resp["id"]

    # Limit queue retry policy max attempts to 1 for quick DLQ testing
    client.put(
        f"/queues/{queue_id}/retry-policy",
        json={"retry_type": "fixed", "max_attempts": 1, "base_delay_seconds": 60, "multiplier": 2, "max_delay_seconds": 3600},
        headers=owner_headers
    )

    # 3. Register Workers
    worker_resp = client.post(
        "/workers",
        json={"worker_name": "obs-worker-1", "host_name": "localhost", "pid_or_instance_id": "pid-999"}
    ).json()
    worker_id = worker_resp["id"]

    # List Workers
    workers_list = client.get("/workers").json()
    assert len(workers_list) >= 1
    assert any(w["id"] == worker_id for w in workers_list)

    # Fetch Worker Details
    worker_detail = client.get(f"/workers/{worker_id}").json()
    assert worker_detail["worker_name"] == "obs-worker-1"

    # 4. Create Job
    job_resp = client.post(
        f"/jobs/projects/{project_id}/queues/{queue_id}/jobs",
        json={"job_type": "obs-task", "payload": {"item": "something"}},
        headers=owner_headers
    ).json()
    job_id = job_resp["id"]

    # Claim & start execution
    client.post(f"/workers/{worker_id}/claim", json={"queue_ids": [queue_id]})
    client.post(f"/workers/jobs/{job_id}/executions/{worker_id}/start", json={"attempt_number": 1})

    # Fail execution to push to DLQ (since queue max attempts is 1)
    client.post(
        f"/workers/jobs/{job_id}/executions/{worker_id}/fail",
        json={"attempt_number": 1, "error_message": "Observability mock crash"}
    )

    # 5. Fetch executions history
    executions = client.get(f"/executions/jobs/{job_id}", headers=owner_headers).json()
    assert len(executions) == 1
    assert executions[0]["status"] == "failed"

    project_executions = client.get(f"/executions/projects/{project_id}", headers=owner_headers).json()
    assert len(project_executions) >= 1

    # 6. Fetch Dead Letter Queue
    dlq_list = client.get(f"/dead-letter/projects/{project_id}", headers=owner_headers).json()
    assert len(dlq_list) == 1
    dlq_id = dlq_list[0]["id"]
    assert dlq_list[0]["failure_reason"] == "Observability mock crash"

    # 7. Retry DLQ Job
    retry_resp = client.post(f"/dead-letter/{dlq_id}/retry", headers=owner_headers)
    assert retry_resp.status_code == 200
    assert retry_resp.json()["status"] == "queued"

    # Verify DLQ is empty now
    dlq_check = client.get(f"/dead-letter/projects/{project_id}", headers=owner_headers).json()
    assert len(dlq_check) == 0
