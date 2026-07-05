from fastapi.testclient import TestClient


def test_queues_api_flow(client: TestClient):
    """Integration test checking full queue lifecycle and settings API endpoints."""

    # 1. Register & Login Owner
    owner_payload = {
        "email": "queue_owner@example.com",
        "password": "ownerpassword",
        "full_name": "Queue Owner"
    }
    client.post("/auth/register", json=owner_payload)
    owner_token = client.post("/auth/login", json={"email": owner_payload["email"], "password": owner_payload["password"]}).json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # 2. Create Organization
    org_resp = client.post("/organizations", json={"name": "Acme Queue", "slug": "acme-q"}, headers=owner_headers).json()
    org_id = org_resp["id"]

    # 3. Create Project
    proj_resp = client.post(f"/projects/organizations/{org_id}/projects", json={"name": "Queue Core", "slug": "q-core"}, headers=owner_headers).json()
    project_id = proj_resp["id"]

    # 4. Create Queue (Owner)
    queue_payload = {
        "name": "default-queue",
        "priority": 1,
        "concurrency_limit": 5,
        "retry_policy": {
            "retry_type": "fixed",
            "max_attempts": 4,
            "base_delay_seconds": 30,
            "multiplier": 2,
            "max_delay_seconds": 120
        }
    }
    response = client.post(f"/queues/projects/{project_id}", json=queue_payload, headers=owner_headers)
    assert response.status_code == 201
    queue = response.json()
    assert queue["name"] == "default-queue"
    assert queue["priority"] == 1
    assert queue["concurrency_limit"] == 5
    assert queue["is_paused"] is False
    queue_id = queue["id"]

    # 5. List project queues
    response = client.get(f"/queues/projects/{project_id}", headers=owner_headers)
    assert response.status_code == 200
    queues = response.json()
    assert len(queues) == 1
    assert queues[0]["id"] == queue_id

    # 6. Retrieve queue details
    response = client.get(f"/queues/{queue_id}", headers=owner_headers)
    assert response.status_code == 200
    assert response.json()["id"] == queue_id

    # 7. Update queue priority and concurrency
    response = client.patch(
        f"/queues/{queue_id}",
        json={"priority": 10, "concurrency_limit": 20},
        headers=owner_headers
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["priority"] == 10
    assert updated["concurrency_limit"] == 20

    # 8. Pause queue
    response = client.post(f"/queues/{queue_id}/pause", headers=owner_headers)
    assert response.status_code == 200
    assert response.json()["is_paused"] is True

    # 9. Resume queue
    response = client.post(f"/queues/{queue_id}/resume", headers=owner_headers)
    assert response.status_code == 200
    assert response.json()["is_paused"] is False

    # 10. Update retry policy
    policy_payload = {
        "retry_type": "exponential",
        "max_attempts": 6,
        "base_delay_seconds": 45,
        "multiplier": 3,
        "max_delay_seconds": 900
    }
    response = client.put(f"/queues/{queue_id}/retry-policy", json=policy_payload, headers=owner_headers)
    assert response.status_code == 200
    policy = response.json()
    assert policy["retry_type"] == "exponential"
    assert policy["max_attempts"] == 6
    assert policy["base_delay_seconds"] == 45
    assert policy["multiplier"] == 3
    assert policy["max_delay_seconds"] == 900

    # 11. Retrieve queue statistics
    response = client.get(f"/queues/{queue_id}/stats", headers=owner_headers)
    assert response.status_code == 200
    stats = response.json()
    assert stats["queued"] == 0
    assert stats["failed"] == 0

    # 12. Delete queue
    response = client.delete(f"/queues/{queue_id}", headers=owner_headers)
    assert response.status_code == 200
