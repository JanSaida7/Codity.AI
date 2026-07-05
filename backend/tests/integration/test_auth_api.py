from fastapi.testclient import TestClient


def test_api_register_and_login_flow(client: TestClient):
    """Test full authentication flow via API: register, login, me, and change-password."""
    
    # 1. Register User
    register_payload = {
        "email": "api_test@example.com",
        "password": "securepassword",
        "full_name": "API Test User"
    }
    
    response = client.post("/auth/register", json=register_payload)
    assert response.status_code == 201
    user_data = response.json()
    assert user_data["email"] == register_payload["email"]
    assert user_data["full_name"] == register_payload["full_name"]
    assert "id" in user_data
    
    # 2. Login User
    login_payload = {
        "email": register_payload["email"],
        "password": register_payload["password"]
    }
    
    response = client.post("/auth/login", json=login_payload)
    assert response.status_code == 200
    token_data = response.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"
    
    token = token_data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 3. Retrieve Profile (/me)
    response = client.get("/auth/me", headers=headers)
    assert response.status_code == 200
    me_data = response.json()
    assert me_data["email"] == register_payload["email"]
    assert me_data["full_name"] == register_payload["full_name"]
    
    # 4. Access /me without Authorization header
    response = client.get("/auth/me")
    assert response.status_code == 401
    
    # 5. Change Password
    change_payload = {
        "old_password": register_payload["password"],
        "new_password": "newsecurepassword"
    }
    
    response = client.post("/auth/change-password", json=change_payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["message"] == "Password changed successfully"
    
    # 6. Verify old credentials fail to login
    response = client.post("/auth/login", json=login_payload)
    assert response.status_code == 401
    
    # 7. Verify new credentials successfully login
    new_login_payload = {
        "email": register_payload["email"],
        "password": "newsecurepassword"
    }
    response = client.post("/auth/login", json=new_login_payload)
    assert response.status_code == 200
