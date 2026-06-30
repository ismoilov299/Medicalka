import secrets
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AuthenticationError, BadRequestError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.models.user import User
from app.models.verification import EmailVerificationToken
from app.repositories.user import UserRepository
from app.repositories.verification import VerificationRepository
from app.schemas.auth import (
    LoginRequest,
    MessageResponse,
    RegisterResponse,
    Token,
    VerificationTokenResponse,
)
from app.schemas.user import UserCreate, UserRead


def _is_expired(expires_at: datetime) -> bool:
    """Whether a token has expired, tolerating naive datetimes from the DB driver."""
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    return expires_at < datetime.now(UTC)


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.tokens = VerificationRepository(session)

    async def register(self, data: UserCreate) -> RegisterResponse:
        if await self.users.get_by_email(data.email):
            raise ConflictError("Email is already registered")
        if await self.users.get_by_username(data.username):
            raise ConflictError("Username is already taken")

        user = User(
            email=data.email,
            username=data.username,
            full_name=data.full_name,
            password_hash=hash_password(data.password),
            is_verified=False,
        )
        self.users.add(user)
        await self.session.flush()  # populate user.id before creating the token

        token = self._new_token(user.id)
        self.tokens.add(token)
        await self.session.commit()
        await self.session.refresh(user)

        return RegisterResponse(
            user=UserRead.model_validate(user),
            verification_token=token.token,
        )

    async def login(self, data: LoginRequest) -> Token:
        user = await self.users.get_by_email(data.email)
        if user is None or not verify_password(data.password, user.password_hash):
            # Same error whether the email exists or not (avoid user enumeration).
            raise AuthenticationError("Invalid email or password")
        return Token(access_token=create_access_token(user.id))

    async def verify_email(self, token_value: str) -> MessageResponse:
        token = await self.tokens.get_by_token(token_value)
        if token is None or token.used_at is not None or _is_expired(token.expires_at):
            raise BadRequestError("Invalid or expired verification token")

        token.user.is_verified = True
        token.used_at = datetime.now(UTC)
        await self.session.commit()
        return MessageResponse(detail="Email verified successfully")

    async def resend_verification(self, user: User) -> VerificationTokenResponse:
        if user.is_verified:
            raise ConflictError("Email is already verified")
        token = self._new_token(user.id)
        self.tokens.add(token)
        await self.session.commit()
        return VerificationTokenResponse(verification_token=token.token)

    def _new_token(self, user_id: uuid.UUID) -> EmailVerificationToken:
        return EmailVerificationToken(
            user_id=user_id,
            token=secrets.token_urlsafe(32),
            expires_at=datetime.now(UTC) + timedelta(hours=settings.email_verification_ttl_hours),
        )


def get_auth_service(session: AsyncSession = Depends(get_db)) -> AuthService:
    return AuthService(session)
