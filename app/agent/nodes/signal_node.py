import asyncio
import structlog
from typing import Dict, Any

from app.agent.state import AgentState
from app.agent.tools.velocity import velocity_check
from app.agent.tools.geo_anomaly import geo_anomaly_check
from app.agent.tools.behaviour import behaviour_profile_check
from app.agent.tools.device_intel import device_intel_check

log = structlog.get_logger(__name__)

async def signal_agent_node(state: AgentState) -> Dict[str, Any]:
    """
    Executes all signal gathering tools in parallel.
    Calculates component scores and computes signal contributions.
    """
    log.info("node.signal_agent.start", msisdn=state.get("msisdn"))
    
    msisdn = state.get("msisdn", "")
    req_city = state.get("request_city", "")
    req_circle = state.get("request_circle", "")
    device_id = state.get("device_id", "")
    
    # Execute tools in parallel
    results = await asyncio.gather(
        velocity_check.ainvoke({"msisdn": msisdn}),
        geo_anomaly_check.ainvoke({"msisdn": msisdn, "request_city": req_city, "request_circle": req_circle}),
        behaviour_profile_check.ainvoke({"msisdn": msisdn}),
        device_intel_check.ainvoke({"msisdn": msisdn, "device_id": device_id}),
        return_exceptions=True
    )
    
    # Handle possible exceptions
    v_score = results[0] if isinstance(results[0], int) else 0
    g_score = results[1] if isinstance(results[1], int) else 0
    b_score = results[2] if isinstance(results[2], int) else 0
    d_score = results[3] if isinstance(results[3], int) else 0

    raw_score = sum([v_score, g_score, b_score, d_score])
    
    # Calculate contributions
    total_for_pct = raw_score if raw_score > 0 else 1
    contributions = {
        "velocity": round((v_score / total_for_pct) * 100, 2),
        "geo": round((g_score / total_for_pct) * 100, 2),
        "behaviour": round((b_score / total_for_pct) * 100, 2),
        "device": round((d_score / total_for_pct) * 100, 2),
    }

    log.info("node.signal_agent.complete", raw_score=raw_score, msisdn=msisdn)
    
    return {
        "velocity_score": v_score,
        "geo_score": g_score,
        "behaviour_score": b_score,
        "device_score": d_score,
        "raw_score": raw_score,
        "signal_contributions": contributions,
        "signal_trace": {"executed": True, "parallel_gather": True}
    }
