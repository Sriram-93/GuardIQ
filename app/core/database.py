"""
app/core/database.py – Async SQLAlchemy engine, session factory,
and dependency-injection helper for FastAPI.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Optional

import structlog
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import AsyncAdaptedQueuePool
from sqlalchemy.orm import DeclarativeBase, MappedColumn, mapped_column
import sqlalchemy as sa

from app.core.config import settings

log = structlog.get_logger(__name__)

# ── Declarative base ──────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""
    pass


# ── Module-level singletons ───────────────────────────────────────────────────
_engine: Optional[AsyncEngine] = None
_session_factory: Optional[async_sessionmaker[AsyncSession]] = None


def _build_engine() -> AsyncEngine:
    """Construct the async engine with appropriate pool settings."""
    pool_kwargs: dict = {}

    if settings.APP_ENV == "production":
        pool_kwargs = {
            "pool_size": settings.DB_POOL_SIZE,
            "max_overflow": settings.DB_MAX_OVERFLOW,
            "pool_timeout": settings.DB_POOL_TIMEOUT,
            "pool_recycle": settings.DB_POOL_RECYCLE,
            "pool_pre_ping": True,
            "poolclass": AsyncAdaptedQueuePool,
        }
    else:
        # For testing / development, NullPool avoids connection leaks
        pool_kwargs = {
            "pool_pre_ping": True,
        }

    engine = create_async_engine(
        settings.DATABASE_URL,
        echo=settings.DB_ECHO,
        future=True,
        connect_args={
            # Tell asyncpg to use UTC for all sessions at the protocol level
            "server_settings": {"timezone": "UTC"}
        },
        **pool_kwargs,
    )

    return engine


async def init_db() -> None:
    """
    Initialise the async engine + session factory.
    Called once during application startup (lifespan).
    """
    global _engine, _session_factory

    _engine = _build_engine()
    _session_factory = async_sessionmaker(
        bind=_engine,
        class_=AsyncSession,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    # Verify connectivity
    try:
        async with _engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        log.info("database.connected", url=_redact_url(settings.DATABASE_URL))
    except Exception as exc:
        log.error("database.connection_failed", error=str(exc))
        raise


async def close_db() -> None:
    """Dispose of the engine connection pool (called on shutdown)."""
    global _engine, _session_factory
    if _engine is not None:
        await _engine.dispose()
        _engine = None
        _session_factory = None
        log.info("database.disconnected")


async def check_db_connection() -> bool:
    """Lightweight connectivity check used by the /ready endpoint."""
    try:
        async with _engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def get_engine() -> AsyncEngine:
    """Return the global engine (must call init_db first)."""
    if _engine is None:
        raise RuntimeError("Database not initialised. Call init_db() first.")
    return _engine


def get_session_factory() -> async_sessionmaker[AsyncSession]:
    """Return the global session factory."""
    if _session_factory is None:
        raise RuntimeError("Database not initialised. Call init_db() first.")
    return _session_factory


# ── FastAPI dependency ────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency that yields an AsyncSession per-request
    and handles commit/rollback automatically.

    Usage::

        @router.post("/items")
        async def create_item(db: AsyncSession = Depends(get_db)):
            ...
    """
    factory = get_session_factory()
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Utility ───────────────────────────────────────────────────────────────────

def _redact_url(url: str) -> str:
    """Remove password from the URL before logging."""
    try:
        from urllib.parse import urlparse, urlunparse
        parsed = urlparse(url)
        redacted = parsed._replace(
            netloc=f"{parsed.username}:***@{parsed.hostname}:{parsed.port}"
        )
        return urlunparse(redacted)
    except Exception:
        return "<redacted>"
