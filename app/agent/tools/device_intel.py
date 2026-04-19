from langchain_core.tools import tool
import structlog

log = structlog.get_logger(__name__)

@tool
async def device_intel_check(msisdn: str, device_id: str) -> int:
    """
    Calculate the device intelligence risk score.
    Detects if the device is a known fraud device, emulated, or anomalous.
    """
    log.info("tool.device_intel_check.start", msisdn=msisdn, device_id=device_id)
    
    if not device_id or device_id == "unknown":
        return 40
        
    # Placeholder logic
    return 5
