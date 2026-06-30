import uuid

from fastapi import Depends
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, PermissionDeniedError
from app.db.session import get_db
from app.models.like import Like
from app.repositories.like import LikeRepository
from app.repositories.post import PostRepository


class LikeService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.posts = PostRepository(session)
        self.likes = LikeRepository(session)

    async def like_post(self, user_id: uuid.UUID, post_id: uuid.UUID) -> None:
        post = await self.posts.get(post_id)
        if post is None:
            raise NotFoundError("Post not found")
        if post.author_id == user_id:
            raise PermissionDeniedError("You cannot like your own post")
        if await self.likes.get(user_id, post_id) is not None:
            raise ConflictError("You have already liked this post")

        self.likes.add(Like(user_id=user_id, post_id=post_id))
        try:
            await self.session.commit()
        except IntegrityError as exc:
            # Guards against a race between the check above and commit (unique constraint).
            await self.session.rollback()
            raise ConflictError("You have already liked this post") from exc

    async def unlike_post(self, user_id: uuid.UUID, post_id: uuid.UUID) -> None:
        like = await self.likes.get(user_id, post_id)
        if like is None:
            raise NotFoundError("Like not found")
        await self.likes.delete(like)
        await self.session.commit()


def get_like_service(session: AsyncSession = Depends(get_db)) -> LikeService:
    return LikeService(session)
