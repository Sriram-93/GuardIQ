from langchain_core.tools import tool
import structlog

log = structlog.get_logger(__name__)

@tool
async def behaviour_profile_check(msisdn: str) -> int:
    """
    Calculate the behaviour risk score.
    Analyzes recent communication patterns (e.g., banking OTP requests, call drops).
    """
    log.info("tool.behaviour_profile_check.start", msisdn=msisdn)
    
    # Placeholder logic
    return 15
