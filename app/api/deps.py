from collections.abc import AsyncGenerator
from fastapi import Security, HTTPException, status
from fastapi.security import APIKeyHeader
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

# Re-exporting from core for clean router dependencies
from app.core.config import settings
from app.core.database import get_db as get_db_core
from app.core.redis_client import get_redis_client

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=True)

def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    if api_key != settings.API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API Key"
        )
    return api_key

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_db_core():
        yield session

async def get_redis() -> Redis:
    return await get_redis_client()
