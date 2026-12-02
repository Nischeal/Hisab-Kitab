def register_user(client, email, name="User"):
    response = client.post(
        "/api/v1/auth/register", json={"name": name, "email": email, "password": "secret123"}
    )
    body = response.json()
    return body["id"], body["token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


def test_group_1_create_with_members(client):
    ram_id, ram_token = register_user(client, "ram@example.com", "Ram")
    sita_id, _ = register_user(client, "sita@example.com", "Sita")

    response = client.post(
        "/api/v1/groups",
        json={"name": "Pokhara Trip", "member_ids": [sita_id]},
        headers=auth_headers(ram_token),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Pokhara Trip"
    member_ids = {m["id"] for m in body["members"]}
    assert member_ids == {ram_id, sita_id}


def test_group_2_list_own_groups_only(client):
    ram_id, ram_token = register_user(client, "ram2@example.com", "Ram")
    _, hari_token = register_user(client, "hari@example.com", "Hari")

    client.post("/api/v1/groups", json={"name": "Ram's Group"}, headers=auth_headers(ram_token))
    client.post("/api/v1/groups", json={"name": "Hari's Group"}, headers=auth_headers(hari_token))

    response = client.get("/api/v1/groups", headers=auth_headers(ram_token))
    assert response.status_code == 200
    names = {g["name"] for g in response.json()}
    assert names == {"Ram's Group"}


def test_group_3_get_detail(client):
    _, ram_token = register_user(client, "ram3@example.com", "Ram")
    create = client.post(
        "/api/v1/groups", json={"name": "Detail Group"}, headers=auth_headers(ram_token)
    )
    group_id = create.json()["id"]

    response = client.get(f"/api/v1/groups/{group_id}", headers=auth_headers(ram_token))
    assert response.status_code == 200
    assert response.json()["name"] == "Detail Group"


def test_group_4_non_member_denied(client):
    _, ram_token = register_user(client, "ram4@example.com", "Ram")
    _, hari_token = register_user(client, "hari4@example.com", "Hari")
    create = client.post(
        "/api/v1/groups", json={"name": "Private Group"}, headers=auth_headers(ram_token)
    )
    group_id = create.json()["id"]

    response = client.get(f"/api/v1/groups/{group_id}", headers=auth_headers(hari_token))
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_group_5_unknown_member_rejected(client):
    _, ram_token = register_user(client, "ram5@example.com", "Ram")
    response = client.post(
        "/api/v1/groups",
        json={"name": "Bad Group", "member_ids": ["00000000-0000-0000-0000-000000000000"]},
        headers=auth_headers(ram_token),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_group_6_get_nonexistent_group(client):
    _, ram_token = register_user(client, "ram6@example.com", "Ram")
    response = client.get(
        "/api/v1/groups/00000000-0000-0000-0000-000000000000", headers=auth_headers(ram_token)
    )
    assert response.status_code == 404
