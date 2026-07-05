from fastapi.testclient import TestClient


def test_projects_api_flow(client: TestClient):
    """Integration test checking full project lifecycle routes."""
    
    # 1. Register & Login Owner
    owner_payload = {
        "email": "proj_owner@example.com",
        "password": "ownerpassword",
        "full_name": "Project Owner"
    }
    client.post("/auth/register", json=owner_payload)
    owner_token = client.post("/auth/login", json={"email": owner_payload["email"], "password": owner_payload["password"]}).json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # 2. Register & Login Regular Member
    member_payload = {
        "email": "proj_member@example.com",
        "password": "memberpassword",
        "full_name": "Project Member"
    }
    client.post("/auth/register", json=member_payload)
    member_token = client.post("/auth/login", json={"email": member_payload["email"], "password": member_payload["password"]}).json()["access_token"]
    member_headers = {"Authorization": f"Bearer {member_token}"}

    # 3. Create Organization (Owner)
    org_payload = {
        "name": "Project Tenant",
        "slug": "proj-tenant"
    }
    org_resp = client.post("/organizations", json=org_payload, headers=owner_headers).json()
    org_id = org_resp["id"]

    # 4. Add Member to Organization
    client.post(
        f"/organizations/{org_id}/members",
        json={"email": member_payload["email"], "role": "member"},
        headers=owner_headers
    )

    # 5. Create Project (Owner)
    proj_payload = {
        "name": "Platform API",
        "slug": "platform-api"
    }
    response = client.post(
        f"/projects/organizations/{org_id}/projects",
        json=proj_payload,
        headers=owner_headers
    )
    assert response.status_code == 201
    project = response.json()
    assert project["name"] == proj_payload["name"]
    assert project["slug"] == proj_payload["slug"]
    assert project["organization_id"] == org_id
    project_id = project["id"]

    # 6. List projects in organization (Member)
    response = client.get(f"/projects/organizations/{org_id}/projects", headers=member_headers)
    assert response.status_code == 200
    projects = response.json()
    assert len(projects) == 1
    assert projects[0]["id"] == project_id

    # 7. Get project details by ID (Member)
    response = client.get(f"/projects/{project_id}", headers=member_headers)
    assert response.status_code == 200
    assert response.json()["id"] == project_id

    # 8. Try updating project as member (Regular User role is not admin) -> should fail
    response = client.patch(
        f"/projects/{project_id}",
        json={"name": "New Name Member"},
        headers=member_headers
    )
    assert response.status_code == 403

    # 9. Update project as owner (Owner has admin/owner privileges) -> should succeed
    response = client.patch(
        f"/projects/{project_id}",
        json={"name": "Modern Platform API", "slug": "modern-api"},
        headers=owner_headers
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["name"] == "Modern Platform API"
    assert updated["slug"] == "modern-api"

    # 10. Delete project as owner
    response = client.delete(f"/projects/{project_id}", headers=owner_headers)
    assert response.status_code == 200
