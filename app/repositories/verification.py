from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.verification import EmailVerificationToken


class VerificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_token(self, token: str) -> EmailVerificationToken | None:
        result = await self.session.execute(
            select(EmailVerificationToken)
            .where(EmailVerificationToken.token == token)
            .options(selectinload(EmailVerificationToken.user))
        )
        return result.scalar_one_or_none()

    def add(self, token: EmailVerificationToken) -> None:
        self.session.add(token)
