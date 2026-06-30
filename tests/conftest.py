"""Pytest fixtures: a fresh schema per test against a real PostgreSQL database.

Each test gets its own engine that creates the schema up front and drops it on teardown,
giving full isolation without leaking state between tests. The app's ``get_db`` dependency
is overridden so requests and fixtures share the same session/connection.

Set ``TEST_DATABASE_URL`` to point at a test database (see README). It must exist already.
"""

import os
from collections.abc import AsyncIterator, Awaitable, Callable

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

import app.models  # noqa: F401  register mappers
from app.core.security import create_access_token, hash_password
from app.db.base import Base
from app.db.session import get_db
from app.main import app as fastapi_app
from app.models.user import User

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/social_test",
)


@pytest_asyncio.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    eng = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield eng
    async with eng.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await eng.dispose()


@pytest_asyncio.fixture
async def db_session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    async with AsyncSession(bind=engine, expire_on_commit=False) as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    async def override_get_db() -> AsyncIterator[AsyncSession]:
        yield db_session

    fastapi_app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    fastapi_app.dependency_overrides.clear()


async def _create_user(
    session: AsyncSession,
    *,
    email: str,
    username: str,
    full_name: str = "Test User",
    password: str = "password123",
    is_verified: bool = False,
) -> User:
    user = User(
        email=email,
        username=username,
        full_name=full_name,
        password_hash=hash_password(password),
        is_verified=is_verified,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest_asyncio.fixture
async def verified_user(db_session: AsyncSession) -> User:
    return await _create_user(
        db_session, email="verified@example.com", username="verified", is_verified=True
    )


@pytest_asyncio.fixture
async def unverified_user(db_session: AsyncSession) -> User:
    return await _create_user(
        db_session, email="unverified@example.com", username="unverif", is_verified=False
    )


@pytest.fixture
def user_factory(
    db_session: AsyncSession,
) -> Callable[..., Awaitable[User]]:
    async def _factory(
        *,
        email: str,
        username: str,
        full_name: str = "Test User",
        password: str = "password123",
        is_verified: bool = True,
    ) -> User:
        return await _create_user(
            db_session,
            email=email,
            username=username,
            full_name=full_name,
            password=password,
            is_verified=is_verified,
        )

    return _factory


@pytest.fixture
def auth_header() -> Callable[[User], dict[str, str]]:
    def _make(user: User) -> dict[str, str]:
        return {"Authorization": f"Bearer {create_access_token(user.id)}"}

    return _make
