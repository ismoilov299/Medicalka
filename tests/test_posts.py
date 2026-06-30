async def _create_post(client, author, auth_header, *, title, content) -> dict:
    resp = await client.post(
        "/api/v1/posts",
        json={"title": title, "content": content},
        headers=auth_header(author),
    )
    return resp.json()


async def test_list_pagination_and_search(client, verified_user, auth_header):
    for i in range(3):
        await _create_post(
            client,
            verified_user,
            auth_header,
            title=f"Apple post {i}",
            content=f"about apples {i}",
        )
    await _create_post(
        client,
        verified_user,
        auth_header,
        title="Banana post",
        content="only bananas here",
    )

    paged = await client.get("/api/v1/posts?limit=2&offset=0")
    assert paged.status_code == 200
    assert paged.json()["total"] == 4
    assert len(paged.json()["items"]) == 2

    searched = await client.get("/api/v1/posts?q=apple")
    assert searched.json()["total"] == 3


async def test_post_detail_includes_comments_and_like_count(client, verified_user, auth_header):
    post = await _create_post(
        client,
        verified_user,
        auth_header,
        title="Detailed post",
        content="with a comment",
    )
    post_id = post["id"]
    await client.post(
        f"/api/v1/posts/{post_id}/comments",
        json={"content": "first comment"},
        headers=auth_header(verified_user),
    )

    detail = await client.get(f"/api/v1/posts/{post_id}")

    assert detail.status_code == 200
    body = detail.json()
    assert body["likes_count"] == 0
    assert len(body["comments"]) == 1
    assert body["comments"][0]["content"] == "first comment"


async def test_feed_returns_users_with_posts_and_likes(
    client, verified_user, user_factory, auth_header
):
    post = await _create_post(
        client,
        verified_user,
        auth_header,
        title="Feed post",
        content="visible in feed",
    )
    liker = await user_factory(email="fan@example.com", username="superfan")
    await client.post(f"/api/v1/posts/{post['id']}/like", headers=auth_header(liker))

    resp = await client.get("/api/v1/feed")

    assert resp.status_code == 200
    body = resp.json()
    author_entry = next(
        item for item in body["items"] if item["username"] == verified_user.username
    )
    assert len(author_entry["posts"]) == 1
    assert author_entry["posts"][0]["likes"] == [str(liker.id)]


async def test_get_missing_post_returns_404(client):
    resp = await client.get("/api/v1/posts/00000000-0000-0000-0000-000000000000")

    assert resp.status_code == 404
