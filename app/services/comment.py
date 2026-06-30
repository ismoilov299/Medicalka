import uuid

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, PermissionDeniedError
from app.db.session import get_db
from app.models.comment import Comment
from app.models.user import User
from app.repositories.comment import CommentRepository
from app.repositories.post import PostRepository
from app.schemas.comment import CommentCreate, CommentRead
from app.schemas.user import AuthorRead


class CommentService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.comments = CommentRepository(session)
        self.posts = PostRepository(session)

    async def list_for_post(self, post_id: uuid.UUID) -> list[CommentRead]:
        if await self.posts.get(post_id) is None:
            raise NotFoundError("Post not found")
        comments = await self.comments.list_for_post(post_id)
        return [CommentRead.model_validate(c) for c in comments]

    async def add_comment(
        self, author: User, post_id: uuid.UUID, data: CommentCreate
    ) -> CommentRead:
        if await self.posts.get(post_id) is None:
            raise NotFoundError("Post not found")

        comment = Comment(post_id=post_id, author_id=author.id, content=data.content)
        self.comments.add(comment)
        await self.session.commit()
        await self.session.refresh(comment)  # load server-side created_at

        # The author is the current user, so we can build the response without a re-query.
        return CommentRead(
            id=comment.id,
            post_id=comment.post_id,
            author=AuthorRead.model_validate(author),
            content=comment.content,
            created_at=comment.created_at,
        )

    async def delete_comment(
        self, user_id: uuid.UUID, post_id: uuid.UUID, comment_id: uuid.UUID
    ) -> None:
        comment = await self.comments.get(comment_id)
        if comment is None or comment.post_id != post_id:
            raise NotFoundError("Comment not found")
        if comment.author_id != user_id:
            raise PermissionDeniedError("You can only delete your own comments")
        await self.comments.delete(comment)
        await self.session.commit()


def get_comment_service(session: AsyncSession = Depends(get_db)) -> CommentService:
    return CommentService(session)
