import structlog
import json
from typing import Dict, Any

from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from pydantic import BaseModel, Field

from app.agent.state import AgentState
from app.agent.adaptive_threshold import AdaptiveThresholdManager
from app.core.config import settings

log = structlog.get_logger(__name__)

class ReasoningOutput(BaseModel):
    adjustment: int = Field(..., ge=-15, le=15, description="Score adjustment between -15 and +15")
    reasoning: str = Field(..., description="Explanation for the adjustment")
    questions: list[str] = Field(default_factory=list, description="Follow up questions for the subscriber")

async def reasoning_agent_node(state: AgentState) -> Dict[str, Any]:
    """
    Evaluates the combined signals from the signal_node.
    Short-circuits if the raw_score exceeds the adaptive threshold.
    Otherwise, invokes the LLM for deep reasoning and fine-grained score adjustment.
    """
    log.info("node.reasoning_agent.start", msisdn=state.get("msisdn"))
    
    raw_score = state.get("raw_score", 0)
    adaptive_threshold = await AdaptiveThresholdManager.get_current_threshold()
    
    # 1. Short-Circuit Check
    if raw_score >= adaptive_threshold:
        log.info("node.reasoning_agent.short_circuit_high", threshold=adaptive_threshold)
        return {
            "decision_route": "SHORT_CIRCUIT",
            "final_score": raw_score,
            "score_adjustment": 0,
            "llm_reasoning": json.dumps({
                "system_alert": "CRITICAL RISK",
                "rules_engine": "Score exceeded automated freeze threshold.",
                "action_taken": "Immediate block applied.",
                "confidence": 0.99
            }, indent=2),
            "llm_questions": [],
            "adaptive_threshold": adaptive_threshold,
            "reasoning_trace": {"short_circuited": True, "reason": "threshold_exceeded"}
        }

    if raw_score < 31:
        log.info("node.reasoning_agent.short_circuit_low", threshold=adaptive_threshold)
        return {
            "decision_route": "SHORT_CIRCUIT_LOW",
            "final_score": raw_score,
            "score_adjustment": 0,
            "llm_reasoning": json.dumps({
                "system_alert": "LOW RISK",
                "rules_engine": "Score falls below baseline risk threshold.",
                "action_taken": "Auto-approve.",
                "confidence": 0.95
            }, indent=2),
            "llm_questions": [],
            "adaptive_threshold": adaptive_threshold,
            "reasoning_trace": {"short_circuited": True, "reason": "low_risk"}
        }

    # 2. LLM Evaluation (Grey Zone 31-69)
    log.info("node.reasoning_agent.llm_evaluation", raw_score=raw_score)
    
    try:
        # Initialize Groq LLM
        llm = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL_FALLBACK,
            temperature=settings.GROQ_TEMPERATURE,
            max_tokens=settings.GROQ_MAX_TOKENS,
            timeout=settings.GROQ_REQUEST_TIMEOUT,
        )
        llm_with_structured_output = llm.with_structured_output(ReasoningOutput)
        
        system_prompt = SystemMessage(content=(
            "You are a sophisticated telecommunications fraud analysis AI. "
            "Your task is to analyze SIM swap risk signals and provide a score adjustment (-15 to +15). "
            "A high adjustment means higher risk. Provide clear reasoning and potential security questions."
        ))
        
        user_prompt = HumanMessage(content=(
            f"Analyze these signals for MSISDN {state.get('msisdn')}:\n"
            f"- Velocity Score: {state.get('velocity_score')}\n"
            f"- Geo Score: {state.get('geo_score')}\n"
            f"- Behaviour Score: {state.get('behaviour_score')}\n"
            f"- Device Score: {state.get('device_score')}\n"
            f"- Raw Score Aggregate: {raw_score}\n"
            "Provide the output perfectly adhering to the requested schema."
        ))
        
        # Invoke LLM
        result: ReasoningOutput = await llm_with_structured_output.ainvoke([system_prompt, user_prompt])
        
        adjustment = result.adjustment
        final_score = raw_score + adjustment
        
        return {
            "decision_route": "LLM_EVALUATED",
            "final_score": final_score,
            "score_adjustment": adjustment,
            "llm_reasoning": json.dumps({
                "llm_analysis": result.reasoning,
                "score_adjustment": adjustment,
                "suggested_questions": result.questions
            }, indent=2),
            "llm_questions": result.questions,
            "adaptive_threshold": adaptive_threshold,
            "reasoning_trace": {"llm_used": True, "model": "llama3-8b-8192"}
        }
        
    except Exception as e:
        log.error("node.reasoning_agent.llm_failure", error=str(e))
        # Fallback logic if Groq fails
        return {
            "decision_route": "FALLBACK_RULE_BASED",
            "final_score": raw_score,  # No adjustment in fallback
            "score_adjustment": 0,
            "llm_reasoning": json.dumps({
                "system_alert": "LLM_FAILURE",
                "rules_engine": "Falling back to rule-based evaluation.",
                "action_taken": "REVIEW",
                "error": str(e)
            }, indent=2),
            "llm_questions": [],
            "adaptive_threshold": adaptive_threshold,
            "reasoning_trace": {"llm_used": False, "fallback": True, "error": str(e)}
        }
