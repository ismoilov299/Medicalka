POST_PAYLOAD = {"title": "A likeable post", "content": "content worth liking"}


async def _create_post(client, author, auth_header) -> str:
    resp = await client.post("/api/v1/posts", json=POST_PAYLOAD, headers=auth_header(author))
    return resp.json()["id"]


async def test_cannot_like_own_post(client, verified_user, auth_header):
    post_id = await _create_post(client, verified_user, auth_header)

    resp = await client.post(f"/api/v1/posts/{post_id}/like", headers=auth_header(verified_user))

    assert resp.status_code == 403


async def test_like_then_double_like_conflicts(client, verified_user, user_factory, auth_header):
    post_id = await _create_post(client, verified_user, auth_header)
    liker = await user_factory(email="liker@example.com", username="liker")

    first = await client.post(f"/api/v1/posts/{post_id}/like", headers=auth_header(liker))
    second = await client.post(f"/api/v1/posts/{post_id}/like", headers=auth_header(liker))

    assert first.status_code == 201
    assert second.status_code == 409


async def test_unverified_user_can_like(client, verified_user, user_factory, auth_header):
    post_id = await _create_post(client, verified_user, auth_header)
    unverified = await user_factory(email="guest@example.com", username="guest", is_verified=False)

    resp = await client.post(f"/api/v1/posts/{post_id}/like", headers=auth_header(unverified))

    assert resp.status_code == 201


async def test_unlike(client, verified_user, user_factory, auth_header):
    post_id = await _create_post(client, verified_user, auth_header)
    liker = await user_factory(email="liker2@example.com", username="liker2")
    await client.post(f"/api/v1/posts/{post_id}/like", headers=auth_header(liker))

    removed = await client.delete(f"/api/v1/posts/{post_id}/like", headers=auth_header(liker))
    removed_again = await client.delete(f"/api/v1/posts/{post_id}/like", headers=auth_header(liker))

    assert removed.status_code == 204
    assert removed_again.status_code == 404
