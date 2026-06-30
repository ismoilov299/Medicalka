import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.comment import Comment
from app.models.post import Post


class PostRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, post_id: uuid.UUID) -> Post | None:
        return await self.session.get(Post, post_id)

    async def get_with_relations(self, post_id: uuid.UUID) -> Post | None:
        result = await self.session.execute(
            select(Post)
            .where(Post.id == post_id)
            .options(
                selectinload(Post.author),
                selectinload(Post.likes),
                selectinload(Post.comments).selectinload(Comment.author),
            )
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        *,
        limit: int,
        offset: int,
        search: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> tuple[Sequence[Post], int]:
        conditions = []
        if search:
            pattern = f"%{search}%"
            conditions.append(or_(Post.title.ilike(pattern), Post.content.ilike(pattern)))
        if date_from is not None:
            conditions.append(Post.created_at >= date_from)
        if date_to is not None:
            conditions.append(Post.created_at <= date_to)

        filtered = select(Post).where(*conditions)
        total = await self.session.scalar(select(func.count()).select_from(filtered.subquery()))
        result = await self.session.execute(
            filtered.options(selectinload(Post.author), selectinload(Post.likes))
            .order_by(Post.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all(), total or 0

    def add(self, post: Post) -> None:
        self.session.add(post)

    async def delete(self, post: Post) -> None:
        await self.session.delete(post)
