from langchain_core.tools import tool
import structlog

log = structlog.get_logger(__name__)

@tool
async def geo_anomaly_check(msisdn: str, request_city: str, request_circle: str) -> int:
    """
    Calculate the geographical anomaly risk score.
    Checks distance between request location and usual subscriber location.
    """
    log.info("tool.geo_anomaly_check.start", msisdn=msisdn, city=request_city, circle=request_circle)
    
    # Placeholder logic (could fetch typical location from Postgres/Redis)
    # E.g., if circle does not match typical circle -> score 60
    # For now, return a baseline value.
    if request_circle.upper() == "UNKNOWN":
        return 50
    return 10
