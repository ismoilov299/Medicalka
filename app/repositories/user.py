import uuid
from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.post import Post
from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: uuid.UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        result = await self.session.execute(select(User).where(User.username == username))
        return result.scalar_one_or_none()

    def add(self, user: User) -> None:
        self.session.add(user)

    async def list_with_posts_and_likes(
        self, *, limit: int, offset: int
    ) -> tuple[Sequence[User], int]:
        """Feed query: users with their posts and each post's likes, eagerly loaded.

        ``selectinload`` issues a constant number of queries (one per relationship level)
        instead of one-per-row, avoiding the N+1 problem.
        """
        total = await self.session.scalar(select(func.count()).select_from(User))
        result = await self.session.execute(
            select(User)
            .options(selectinload(User.posts).selectinload(Post.likes))
            .order_by(User.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all(), total or 0
