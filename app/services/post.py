import uuid
from datetime import datetime

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.db.session import get_db
from app.models.post import Post
from app.repositories.post import PostRepository
from app.schemas.comment import CommentRead
from app.schemas.common import Page
from app.schemas.post import PostCreate, PostDetail, PostRead, PostUpdate
from app.schemas.user import AuthorRead


class PostService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.posts = PostRepository(session)

    async def list_posts(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> Page[PostRead]:
        items, total = await self.posts.list(
            limit=limit,
            offset=offset,
            search=search,
            date_from=date_from,
            date_to=date_to,
        )
        return Page[PostRead](
            items=[self._to_read(p) for p in items],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def get_post(self, post_id: uuid.UUID) -> PostDetail:
        post = await self.posts.get_with_relations(post_id)
        if post is None:
            raise NotFoundError("Post not found")
        return self._to_detail(post)

    async def create_post(self, author_id: uuid.UUID, data: PostCreate) -> PostRead:
        post = Post(author_id=author_id, title=data.title, content=data.content)
        self.posts.add(post)
        await self.session.commit()
        # Reload with author + likes so the response can be serialized without lazy IO.
        created = await self.posts.get_with_relations(post.id)
        assert created is not None
        return self._to_read(created)

    async def update_post(
        self, user_id: uuid.UUID, post_id: uuid.UUID, data: PostUpdate
    ) -> PostRead:
        post = await self.posts.get_with_relations(post_id)
        if post is None:
            raise NotFoundError("Post not found")
        if post.author_id != user_id:
            raise PermissionDeniedError("You can only edit your own posts")

        if data.title is not None:
            post.title = data.title
        if data.content is not None:
            post.content = data.content

        await self.session.commit()
        refreshed = await self.posts.get_with_relations(post.id)
        assert refreshed is not None
        return self._to_read(refreshed)

    async def delete_post(self, user_id: uuid.UUID, post_id: uuid.UUID) -> None:
        post = await self.posts.get(post_id)
        if post is None:
            raise NotFoundError("Post not found")
        if post.author_id != user_id:
            raise PermissionDeniedError("You can only delete your own posts")
        await self.posts.delete(post)
        await self.session.commit()

    @staticmethod
    def _to_read(post: Post) -> PostRead:
        return PostRead(
            id=post.id,
            title=post.title,
            content=post.content,
            author=AuthorRead.model_validate(post.author),
            likes_count=len(post.likes),
            created_at=post.created_at,
            updated_at=post.updated_at,
        )

    @staticmethod
    def _to_detail(post: Post) -> PostDetail:
        return PostDetail(
            id=post.id,
            title=post.title,
            content=post.content,
            author=AuthorRead.model_validate(post.author),
            likes_count=len(post.likes),
            created_at=post.created_at,
            updated_at=post.updated_at,
            comments=[CommentRead.model_validate(c) for c in post.comments],
        )


def get_post_service(session: AsyncSession = Depends(get_db)) -> PostService:
    return PostService(session)
