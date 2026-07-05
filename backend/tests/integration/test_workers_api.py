from fastapi.testclient import TestClient


def test_workers_api_flow(client: TestClient):
    """Integration test checking full worker API flows (register, heartbeats, claims, executions)."""

    # 1. Register & Login Owner
    owner_payload = {
        "email": "worker_api_owner@example.com",
        "password": "ownerpassword",
        "full_name": "Worker Owner"
    }
    client.post("/auth/register", json=owner_payload)
    owner_token = client.post("/auth/login", json={"email": owner_payload["email"], "password": owner_payload["password"]}).json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # 2. Create Org, Project, Queue
    org_resp = client.post("/organizations", json={"name": "Worker Tenant", "slug": "worker-tenant"}, headers=owner_headers).json()
    org_id = org_resp["id"]
    proj_resp = client.post(f"/projects/organizations/{org_id}/projects", json={"name": "Worker Project", "slug": "worker-proj"}, headers=owner_headers).json()
    project_id = proj_resp["id"]
    queue_resp = client.post(f"/queues/projects/{project_id}", json={"name": "worker-queue", "priority": 1, "concurrency_limit": 5}, headers=owner_headers).json()
    queue_id = queue_resp["id"]

    # 3. Create Immediate Task Job
    job_resp = client.post(
        f"/jobs/projects/{project_id}/queues/{queue_id}/jobs",
        json={"job_type": "download-file", "payload": {"file_id": 99}},
        headers=owner_headers
    ).json()
    job_id = job_resp["id"]

    # 4. Register Worker
    register_resp = client.post(
        "/workers",
        json={"worker_name": "worker-node-1", "host_name": "localhost", "pid_or_instance_id": "pid-777"}
    )
    assert register_resp.status_code == 201
    worker = register_resp.json()
    worker_id = worker["id"]
    assert worker["worker_name"] == "worker-node-1"
    assert worker["status"] == "active"

    # 5. Send Heartbeat
    hb_resp = client.post(
        f"/workers/{worker_id}/heartbeat",
        json={"cpu_usage": 15, "memory_usage": 45, "active_job_count": 0, "queue_snapshot": {}}
    )
    assert hb_resp.status_code == 200
    assert hb_resp.json()["status"] == "ok"

    # 6. Claim Job Atomically
    claim_resp = client.post(
        f"/workers/{worker_id}/claim",
        json={"queue_ids": [queue_id]}
    )
    assert claim_resp.status_code == 200
    claimed_job = claim_resp.json()
    assert claimed_job is not None
    assert claimed_job["id"] == job_id
    assert claimed_job["status"] == "claimed"
    assert claimed_job["attempts"] == 1

    # 7. Start Job Execution
    start_resp = client.post(
        f"/workers/jobs/{job_id}/executions/{worker_id}/start",
        json={"attempt_number": 1}
    )
    assert start_resp.status_code == 200
    exec_record = start_resp.json()
    assert exec_record["status"] == "started"
    assert exec_record["attempt_number"] == 1

    # 8. Complete Job Execution
    complete_resp = client.post(
        f"/workers/jobs/{job_id}/executions/{worker_id}/complete",
        json={"attempt_number": 1, "duration_ms": 350}
    )
    assert complete_resp.status_code == 200
    complete_record = complete_resp.json()
    assert complete_record["status"] == "succeeded"
    assert complete_record["duration_ms"] == 350

    # 9. Verify Job state completed
    job_details = client.get(f"/jobs/{job_id}", headers=owner_headers).json()
    assert job_details["status"] == "completed"
