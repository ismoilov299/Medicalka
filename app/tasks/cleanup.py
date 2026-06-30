"""Background cleanup task: remove stale unverified users (§1.11)."""

import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.models.user import User
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


async def _cleanup_unverified_users() -> int:
    cutoff = datetime.now(UTC) - timedelta(hours=settings.unverified_user_ttl_hours)
    # Each Celery task call uses a fresh event loop (asyncio.run), so we must NOT reuse the
    # app's global pooled engine here. A short-lived NullPool engine avoids cross-loop reuse.
    engine = create_async_engine(settings.database_url, poolclass=NullPool)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with session_factory() as session:
            # Related rows (posts/comments/likes/tokens) are removed via ON DELETE CASCADE.
            result = await session.execute(
                delete(User).where(User.is_verified.is_(False), User.created_at < cutoff)
            )
            await session.commit()
            return result.rowcount or 0
    finally:
        await engine.dispose()


@celery_app.task(name="app.tasks.cleanup.cleanup_unverified_users")
def cleanup_unverified_users() -> int:
    """Delete unverified users older than ``UNVERIFIED_USER_TTL_HOURS``.

    Celery workers are synchronous, so the async DB work runs inside ``asyncio.run``.
    """
    deleted = asyncio.run(_cleanup_unverified_users())
    logger.info("cleanup_unverified_users removed %s user(s)", deleted)
    return deleted
