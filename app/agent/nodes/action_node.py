import structlog
from typing import Dict, Any

from app.agent.state import AgentState
from app.agent.adaptive_threshold import AdaptiveThresholdManager
from app.core.redis_client import redis_cache

log = structlog.get_logger(__name__)

async def action_agent_node(state: AgentState) -> Dict[str, Any]:
    """
    Final decision node. 
    Routes to FREEZE / HOLD / APPROVE based on final score and adaptive threshold.
    Writes telemetry and sets cooldown TTL keys.
    """
    log.info("node.action_agent.start", msisdn=state.get("msisdn"))
    
    msisdn = state.get("msisdn", "")
    final_score = state.get("final_score", 0)
    adaptive_threshold = state.get("adaptive_threshold") or await AdaptiveThresholdManager.get_current_threshold()
    circle = state.get("request_circle", "UNKNOWN")
    
    # Decision matrix
    if final_score >= adaptive_threshold:
        decision = "FREEZE"
    elif final_score >= 31: # Threshold for Hold
        decision = "HOLD"
    else:
        decision = "APPROVE"
        
    log.info("node.action_agent.decision", decision=decision, final_score=final_score, threshold=adaptive_threshold)
    
    action_trace = {
        "decision": decision,
        "score_used": final_score,
        "threshold_used": adaptive_threshold
    }

    # Side-effects
    if decision == "FREEZE":
        # 1. Write freeze_rate:{circle} (simulated update)
        freeze_key = f"freeze_rate:{circle}"
        await redis_cache.client.incr(freeze_key)
        await redis_cache.client.expire(freeze_key, 3600)  # 1hr sliding window
        
        # 2. Call record_freeze
        await AdaptiveThresholdManager.record_freeze()
        
        # 3. Set cooldown:{msisdn}
        cooldown_key = f"cooldown:{msisdn}"
        await redis_cache.client.setex(cooldown_key, 7200, "FREEZE_COOLDOWN") # 2hr TTL
        
        action_trace["cooldown_applied"] = True
        action_trace["freeze_recorded"] = True

    return {
        "decision": decision,
        "action_trace": action_trace,
        "bank_notified": decision == "FREEZE",
        "subscriber_alerted": decision in ["FREEZE", "HOLD"],
        "audit_logged": True
    }
