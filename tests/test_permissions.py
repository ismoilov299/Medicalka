POST_PAYLOAD = {"title": "Hello world", "content": "some interesting content"}

REGISTER_PAYLOAD = {
    "email": "bob@example.com",
    "username": "bobby",
    "full_name": "Bob Jones",
    "password": "password123",
}


async def test_unverified_user_cannot_create_post(client, unverified_user, auth_header):
    resp = await client.post(
        "/api/v1/posts", json=POST_PAYLOAD, headers=auth_header(unverified_user)
    )

    assert resp.status_code == 403


async def test_unverified_user_cannot_comment(client, verified_user, unverified_user, auth_header):
    created = await client.post(
        "/api/v1/posts", json=POST_PAYLOAD, headers=auth_header(verified_user)
    )
    post_id = created.json()["id"]

    resp = await client.post(
        f"/api/v1/posts/{post_id}/comments",
        json={"content": "nice post"},
        headers=auth_header(unverified_user),
    )

    assert resp.status_code == 403


async def test_verified_user_can_create_post(client, verified_user, auth_header):
    resp = await client.post("/api/v1/posts", json=POST_PAYLOAD, headers=auth_header(verified_user))

    assert resp.status_code == 201
    assert resp.json()["title"] == POST_PAYLOAD["title"]
    assert resp.json()["author"]["username"] == verified_user.username


async def test_non_owner_cannot_update_post(client, verified_user, user_factory, auth_header):
    created = await client.post(
        "/api/v1/posts", json=POST_PAYLOAD, headers=auth_header(verified_user)
    )
    post_id = created.json()["id"]
    other = await user_factory(email="eve@example.com", username="eve_user")

    resp = await client.patch(
        f"/api/v1/posts/{post_id}",
        json={"title": "Hacked title"},
        headers=auth_header(other),
    )

    assert resp.status_code == 403


async def test_non_owner_cannot_delete_post(client, verified_user, user_factory, auth_header):
    created = await client.post(
        "/api/v1/posts", json=POST_PAYLOAD, headers=auth_header(verified_user)
    )
    post_id = created.json()["id"]
    other = await user_factory(email="mallory@example.com", username="mallory")

    resp = await client.delete(f"/api/v1/posts/{post_id}", headers=auth_header(other))

    assert resp.status_code == 403


async def test_verify_email_flow_marks_user_verified(client):
    register = await client.post("/api/v1/auth/register", json=REGISTER_PAYLOAD)
    token = register.json()["verification_token"]

    verify = await client.get(f"/api/v1/auth/verify-email?token={token}")
    assert verify.status_code == 200

    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": REGISTER_PAYLOAD["email"],
            "password": REGISTER_PAYLOAD["password"],
        },
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    me = await client.get("/api/v1/auth/me", headers=headers)

    assert me.json()["is_verified"] is True


async def test_verify_email_rejects_invalid_token(client):
    resp = await client.get("/api/v1/auth/verify-email?token=does-not-exist")

    assert resp.status_code == 400
