from __future__ import annotations

from datetime import datetime, timezone

import redis.asyncio as aioredis

from app.config import get_settings

_REDIS: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _REDIS
    if _REDIS is None:
        settings = get_settings()
        _REDIS = aioredis.from_url(settings.redis_url, decode_responses=True)
    return _REDIS


async def close_redis() -> None:
    global _REDIS
    if _REDIS is not None:
        await _REDIS.aclose()
        _REDIS = None


def _seconds_until_midnight() -> int:
    """Return seconds remaining until UTC midnight."""
    now = datetime.now(tz=timezone.utc)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    if midnight <= now:
        from datetime import timedelta
        midnight += timedelta(days=1)
    return int((midnight - now).total_seconds())


async def check_and_increment(ip: str) -> tuple[bool, int]:
    """
    Check throttle for the given IP.

    Returns (allowed, current_count).
    If allowed, the counter has already been incremented.
    Limit resets daily at UTC midnight.
    """
    settings = get_settings()
    redis = get_redis()
    key = f"throttle:{ip}"

    pipe = redis.pipeline()
    pipe.incr(key)
    pipe.ttl(key)
    results = await pipe.execute()

    count: int = results[0]
    ttl: int = results[1]

    if ttl == -1:
        await redis.expire(key, _seconds_until_midnight())

    allowed = count <= settings.throttle_limit
    return allowed, count
