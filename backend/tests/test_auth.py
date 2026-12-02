def register(client, email="ram@example.com", password="secret123", name="Ram Shrestha"):
    return client.post("/api/v1/auth/register", json={"name": name, "email": email, "password": password})


def test_auth_1_register_success(client):
    response = register(client)
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Ram Shrestha"
    assert body["email"] == "ram@example.com"
    assert "token" in body and len(body["token"]) > 0


def test_auth_2_duplicate_email_rejected(client):
    register(client)
    response = register(client)
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ALREADY_EXISTS"


def test_auth_3_login_success(client):
    register(client)
    response = client.post(
        "/api/v1/auth/login", json={"identifier": "ram@example.com", "password": "secret123"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == "ram@example.com"
    assert "token" in body


def test_auth_4_login_wrong_password_rejected(client):
    register(client)
    response = client.post(
        "/api/v1/auth/login", json={"identifier": "ram@example.com", "password": "wrong-password"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_auth_5_protected_route_without_jwt_rejected(client):
    response = client.get("/api/v1/me")
    assert response.status_code == 403  # no Authorization header at all (HTTPBearer default)


def test_auth_6_protected_route_with_jwt_succeeds(client):
    token = register(client).json()["token"]
    response = client.get("/api/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["name"] == "Ram Shrestha"


def test_auth_7_register_requires_email_or_phone(client):
    response = client.post(
        "/api/v1/auth/register", json={"name": "No Contact", "password": "secret123"}
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
