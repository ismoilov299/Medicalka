REGISTER_PAYLOAD = {
    "email": "alice@example.com",
    "username": "alice",
    "full_name": "Alice Smith",
    "password": "password123",
}


async def test_register_success(client):
    resp = await client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)

    assert resp.status_code == 201
    body = resp.json()
    assert body["user"]["email"] == REGISTER_PAYLOAD["email"]
    assert body["user"]["username"] == REGISTER_PAYLOAD["username"]
    assert body["user"]["is_verified"] is False
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]
    assert body["verification_token"]


async def test_register_duplicate_email(client):
    await client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)
    duplicate = {**REGISTER_PAYLOAD, "username": "alice_two"}

    resp = await client.post("/api/v1/auth/register", json=duplicate)

    assert resp.status_code == 409


async def test_register_duplicate_username(client):
    await client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)
    duplicate = {**REGISTER_PAYLOAD, "email": "other@example.com"}

    resp = await client.post("/api/v1/auth/register", json=duplicate)

    assert resp.status_code == 409


async def test_register_invalid_username(client):
    invalid = {**REGISTER_PAYLOAD, "username": "ab"}  # shorter than 3 chars

    resp = await client.post("/api/v1/auth/register", json=invalid)

    assert resp.status_code == 422


async def test_login_success(client):
    await client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)

    resp = await client.post(
        "/api/v1/auth/login",
        json={
            "email": REGISTER_PAYLOAD["email"],
            "password": REGISTER_PAYLOAD["password"],
        },
    )

    assert resp.status_code == 200
    assert resp.json()["access_token"]
    assert resp.json()["token_type"] == "bearer"


async def test_login_wrong_password(client):
    await client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)

    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": REGISTER_PAYLOAD["email"], "password": "wrong-password"},
    )

    assert resp.status_code == 401


async def test_me_without_token_is_unauthorized(client):
    resp = await client.get("/api/v1/auth/me")

    assert resp.status_code == 401


async def test_me_with_valid_token(client, verified_user, auth_header):
    resp = await client.get("/api/v1/auth/me", headers=auth_header(verified_user))

    assert resp.status_code == 200
    assert resp.json()["email"] == verified_user.email


async def test_me_with_invalid_token(client):
    resp = await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-real-token"})

    assert resp.status_code == 401
