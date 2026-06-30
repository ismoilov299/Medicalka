"""Redis-backed fixed-window rate limiter (used to protect the login endpoint).

Implemented with a simple ``INCR`` + ``EXPIRE`` counter per identifier. The limiter is
intentionally *fail-open*: if Redis is unavailable we log and allow the request rather than
locking everyone out of login. This is a deliberate availability-over-strictness trade-off.
"""

import logging

import redis.asyncio as aioredis
from redis.exceptions import RedisError

from app.core.config import settings

logger = logging.getLogger(__name__)

# Connection is created lazily; no network call happens at import time.
_redis = aioredis.from_url(settings.redis_url, decode_responses=True)


class RateLimitExceededError(Exception):
    """Raised when an identifier exceeds the configured attempt budget."""

    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__("Rate limit exceeded")


async def enforce_rate_limit(identifier: str) -> None:
    """Increment the counter for ``identifier`` and raise if over the limit.

    Fails open on Redis errors.
    """
    key = f"rl:login:{identifier}"
    window = settings.login_rate_limit_window_seconds
    try:
        count = await _redis.incr(key)
        if count == 1:
            await _redis.expire(key, window)
        if count > settings.login_rate_limit_attempts:
            ttl = await _redis.ttl(key)
            raise RateLimitExceededError(retry_after=max(ttl, 1))
    except RedisError:
        logger.warning("Rate limiter unavailable (Redis error); allowing request")
