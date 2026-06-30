from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.repositories.user import UserRepository
from app.schemas.common import Page
from app.schemas.feed import PostInFeed, UserFeed


class FeedService:
    """Builds the /feed (a.k.a. /all) response: users -> their posts -> like user-ids."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def get_feed(self, *, limit: int, offset: int) -> Page[UserFeed]:
        users, total = await self.users.list_with_posts_and_likes(limit=limit, offset=offset)
        items = [
            UserFeed(
                username=user.username,
                posts=[
                    PostInFeed(
                        id=post.id,
                        title=post.title,
                        content=post.content,
                        likes=[like.user_id for like in post.likes],
                    )
                    for post in user.posts
                ],
            )
            for user in users
        ]
        return Page[UserFeed](items=items, total=total, limit=limit, offset=offset)


def get_feed_service(session: AsyncSession = Depends(get_db)) -> FeedService:
    return FeedService(session)
