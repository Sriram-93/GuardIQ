from langchain_core.tools import tool
import structlog
from app.core.redis_client import redis_cache

log = structlog.get_logger(__name__)

@tool
async def velocity_check(msisdn: str) -> int:
    """
    Calculate the swap velocity risk score.
    Higher score indicates higher risk (e.g., multiple swaps in a short time).
    """
    log.info("tool.velocity_check.start", msisdn=msisdn)
    
    # Example logic using Redis for swap history
    history_key = f"swap_history:{msisdn}"
    count = await redis_cache.client.zcount(history_key, "-inf", "+inf")
    
    if count == 0:
        return 0
    elif count == 1:
        return 20
    elif count == 2:
        return 50
    else:
        return 90
