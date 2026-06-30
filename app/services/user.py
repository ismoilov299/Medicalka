from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError
from app.db.session import get_db
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserRead, UserUpdate


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def update_profile(self, user: User, data: UserUpdate) -> UserRead:
        if data.username is not None and data.username != user.username:
            existing = await self.users.get_by_username(data.username)
            if existing is not None and existing.id != user.id:
                raise ConflictError("Username is already taken")
            user.username = data.username
        if data.full_name is not None:
            user.full_name = data.full_name

        await self.session.commit()
        await self.session.refresh(user)
        return UserRead.model_validate(user)


def get_user_service(session: AsyncSession = Depends(get_db)) -> UserService:
    return UserService(session)
