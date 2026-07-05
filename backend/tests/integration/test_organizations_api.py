from fastapi.testclient import TestClient


def test_organizations_and_members_api_flow(client: TestClient):
    """Integration test checking full organization lifecycle and member management routes."""
    
    # 1. Register & Login Owner
    owner_payload = {
        "email": "org_owner@example.com",
        "password": "ownerpassword",
        "full_name": "Org Owner"
    }
    client.post("/auth/register", json=owner_payload)
    owner_token = client.post("/auth/login", json={"email": owner_payload["email"], "password": owner_payload["password"]}).json()["access_token"]
    owner_headers = {"Authorization": f"Bearer {owner_token}"}

    # 2. Register a regular user to add as a member later
    member_payload = {
        "email": "org_member@example.com",
        "password": "memberpassword",
        "full_name": "Org Member"
    }
    member_resp = client.post("/auth/register", json=member_payload).json()
    member_id = member_resp["id"]
    member_token = client.post("/auth/login", json={"email": member_payload["email"], "password": member_payload["password"]}).json()["access_token"]
    member_headers = {"Authorization": f"Bearer {member_token}"}

    # 3. Create Organization (Owner)
    org_payload = {
        "name": "Acme Corp",
        "slug": "acme-corp"
    }
    response = client.post("/organizations", json=org_payload, headers=owner_headers)
    assert response.status_code == 201
    org = response.json()
    assert org["name"] == org_payload["name"]
    assert org["slug"] == org_payload["slug"]
    org_id = org["id"]

    # 4. List user's organizations (Owner)
    response = client.get("/organizations", headers=owner_headers)
    assert response.status_code == 200
    orgs = response.json()
    assert len(orgs) == 1
    assert orgs[0]["id"] == org_id

    # 5. List user's organizations (Regular User before added) -> should be empty
    response = client.get("/organizations", headers=member_headers)
    assert response.status_code == 200
    assert len(response.json()) == 0

    # 6. Get Org details (Regular User before added) -> should return 403 Forbidden
    response = client.get(f"/organizations/{org_id}", headers=member_headers)
    assert response.status_code == 403

    # 7. Add Regular User as Member (Owner)
    add_member_payload = {
        "email": member_payload["email"],
        "role": "member"
    }
    response = client.post(f"/organizations/{org_id}/members", json=add_member_payload, headers=owner_headers)
    assert response.status_code == 201
    added_member = response.json()
    assert added_member["user_id"] == member_id
    assert added_member["role"] == "member"

    # 8. List organization members (Owner) -> should return 2 members
    response = client.get(f"/organizations/{org_id}/members", headers=owner_headers)
    assert response.status_code == 200
    members = response.json()
    assert len(members) == 2
    emails = [m["email"] for m in members]
    assert owner_payload["email"] in emails
    assert member_payload["email"] in emails

    # 9. Get Org details (Regular User after added) -> should now succeed
    response = client.get(f"/organizations/{org_id}", headers=member_headers)
    assert response.status_code == 200
    assert response.json()["id"] == org_id

    # 10. Update Member Role (Owner promoting member to admin)
    response = client.patch(
        f"/organizations/{org_id}/members/{member_id}",
        json={"role": "admin"},
        headers=owner_headers
    )
    assert response.status_code == 200
    assert response.json()["role"] == "admin"

    # 11. Remove Member from Organization (Owner removing member)
    response = client.delete(f"/organizations/{org_id}/members/{member_id}", headers=owner_headers)
    assert response.status_code == 200

    # 12. Delete Organization (Owner)
    response = client.delete(f"/organizations/{org_id}", headers=owner_headers)
    assert response.status_code == 200
