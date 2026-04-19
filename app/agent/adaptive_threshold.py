import structlog
from typing import Optional
from app.core.redis_client import redis_cache

log = structlog.get_logger(__name__)

class AdaptiveThresholdManager:
    """
    Manages dynamic risk thresholds based on recent free/false-positive metrics.
    Operates via Redis.
    """
    
    BASE_THRESHOLD_KEY = "agent_threshold:current"
    FREEZE_COUNT_KEY = "agent_threshold:freeze_count_1h"
    FP_COUNT_KEY = "agent_threshold:fp_count_1h"

    DEFAULT_THRESHOLD = 70
    
    @classmethod
    async def get_current_threshold(cls) -> int:
        """Fetch the current adaptive risk threshold."""
        val = await redis_cache.client.get(cls.BASE_THRESHOLD_KEY)
        if val is None:
            return cls.DEFAULT_THRESHOLD
        return int(val)

    @classmethod
    async def update_threshold(cls, new_threshold: int) -> None:
        """Manually or algorithmically update the threshold."""
        await redis_cache.client.set(cls.BASE_THRESHOLD_KEY, new_threshold)
        log.info("adaptive_threshold.updated", new_threshold=new_threshold)

    @classmethod
    async def record_freeze(cls) -> None:
        """Increment the 1h freeze counter."""
        count = await redis_cache.client.incr(cls.FREEZE_COUNT_KEY)
        # Set expiry only on the first increment
        if count == 1:
            await redis_cache.client.expire(cls.FREEZE_COUNT_KEY, 3600)
    
    @classmethod
    async def record_false_positive(cls) -> None:
        """Increment the 1h false positive counter."""
        count = await redis_cache.client.incr(cls.FP_COUNT_KEY)
        if count == 1:
            await redis_cache.client.expire(cls.FP_COUNT_KEY, 3600)
