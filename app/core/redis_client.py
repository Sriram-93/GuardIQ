"""
app/core/redis_client.py – Async Redis connection pool using the
official `redis` package (v5+, which exposes aioredis-compatible API).
"""

from __future__ import annotations

import json
from typing import Any, Optional

import structlog
import redis.asyncio as aioredis
from redis.asyncio import ConnectionPool, Redis
from redis.asyncio.retry import Retry
from redis.backoff import ExponentialBackoff
from redis.exceptions import RedisError

from app.core.config import settings

log = structlog.get_logger(__name__)

# ── Module-level singletons ───────────────────────────────────────────────────
_pool: Optional[ConnectionPool] = None
_client: Optional[Redis] = None


def _build_pool() -> ConnectionPool:
    """Create an async connection pool with retry + backoff."""
    retry = Retry(
        ExponentialBackoff(cap=10, base=1),
        retries=3,
    )
    pool = aioredis.ConnectionPool.from_url(
        settings.REDIS_URL,
        max_connections=settings.REDIS_MAX_CONNECTIONS,
        decode_responses=True,
        retry=retry,
        retry_on_error=[RedisError],
        socket_connect_timeout=5,
        socket_timeout=5,
        health_check_interval=30,
    )
    return pool


async def init_redis() -> None:
    """
    Initialise the global Redis pool + client.
    Called once during application startup (lifespan).
    """
    global _pool, _client

    _pool = _build_pool()
    _client = Redis(connection_pool=_pool)

    # Verify connectivity
    try:
        pong = await _client.ping()
        if pong:
            log.info("redis.connected", host=settings.REDIS_HOST, port=settings.REDIS_PORT)
        else:
            raise RuntimeError("Redis PING returned unexpected response")
    except Exception as exc:
        log.error("redis.connection_failed", error=str(exc))
        raise


async def close_redis() -> None:
    """Gracefully close all Redis connections (called on shutdown)."""
    global _pool, _client
    if _client is not None:
        await _client.aclose()
        _client = None
    if _pool is not None:
        await _pool.aclose()
        _pool = None
    log.info("redis.disconnected")


async def check_redis_connection() -> bool:
    """Lightweight connectivity check used by the /ready endpoint."""
    try:
        client = get_redis()
        return await client.ping()
    except Exception:
        return False


def get_redis() -> Redis:
    """Return the global Redis client (must call init_redis first)."""
    if _client is None:
        raise RuntimeError("Redis not initialised. Call init_redis() first.")
    return _client


# ── FastAPI dependency ────────────────────────────────────────────────────────

async def get_redis_client() -> Redis:
    """
    FastAPI dependency that returns the shared Redis client.

    Usage::

        @router.get("/scores")
        async def get_scores(redis: Redis = Depends(get_redis_client)):
            ...
    """
    return get_redis()


# ── High-level helpers ────────────────────────────────────────────────────────

class RedisCache:
    """
    Thin wrapper around the Redis client with JSON serialisation
    and typed TTL helpers.
    """

    def __init__(self, client: Optional[Redis] = None):
        self._client = client

    @property
    def client(self) -> Redis:
        return self._client or get_redis()

    # ── Generic JSON cache ────────────────────────────────────
    async def set_json(self, key: str, value: Any, ttl: int = settings.REDIS_TTL_MEDIUM) -> None:
        await self.client.setex(key, ttl, json.dumps(value, default=str))

    async def get_json(self, key: str) -> Optional[Any]:
        raw = await self.client.get(key)
        if raw is None:
            return None
        return json.loads(raw)

    async def delete(self, key: str) -> int:
        return await self.client.delete(key)

    async def exists(self, key: str) -> bool:
        return bool(await self.client.exists(key))

    async def ttl(self, key: str) -> int:
        return await self.client.ttl(key)

    # ── Risk score cache ──────────────────────────────────────
    async def cache_risk_score(self, msisdn: str, score: float, signals: dict) -> None:
        key = f"risk_score:{msisdn}"
        await self.set_json(key, {"score": score, "signals": signals}, ttl=settings.REDIS_TTL_SHORT)

    async def get_cached_risk_score(self, msisdn: str) -> Optional[dict]:
        return await self.get_json(f"risk_score:{msisdn}")

    # ── Subscriber profile cache ──────────────────────────────
    async def cache_subscriber(self, subscriber_id: str, profile: dict) -> None:
        key = f"subscriber:{subscriber_id}"
        await self.set_json(key, profile, ttl=settings.REDIS_TTL_MEDIUM)

    async def get_cached_subscriber(self, subscriber_id: str) -> Optional[dict]:
        return await self.get_json(f"subscriber:{subscriber_id}")

    async def invalidate_subscriber(self, subscriber_id: str) -> None:
        await self.delete(f"subscriber:{subscriber_id}")

    # ── Rate limiting (sliding window) ────────────────────────
    async def is_rate_limited(self, key: str, limit: int, window_seconds: int) -> bool:
        """
        Sliding window rate limiter using a Redis sorted set.
        Returns True if the caller is over the limit.
        """
        import time
        now = time.time()
        pipe = self.client.pipeline()
        pipe.zremrangebyscore(key, "-inf", now - window_seconds)
        pipe.zadd(key, {str(now): now})
        pipe.zcard(key)
        pipe.expire(key, window_seconds)
        results = await pipe.execute()
        count = results[2]
        return count > limit

    # ── Distributed lock (for swap request dedup) ─────────────
    async def acquire_lock(self, resource: str, ttl: int = 30) -> bool:
        """
        Acquire a Redis-based distributed lock.
        Returns True if lock was acquired, False otherwise.
        """
        key = f"lock:{resource}"
        result = await self.client.set(key, "1", nx=True, ex=ttl)
        return result is not None

    async def release_lock(self, resource: str) -> None:
        await self.client.delete(f"lock:{resource}")


# Module-level singleton helper
redis_cache = RedisCache()
