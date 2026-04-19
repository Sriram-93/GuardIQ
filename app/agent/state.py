from typing import TypedDict, Dict, Any, List

class AgentState(TypedDict):
    """
    State dictionary for the GuardIQ LangGraph evaluation process.
    Contains inputs, intermediate scores, outputs, and telemetry.
    """
    
    # Inputs
    msisdn: str
    request_city: str
    request_circle: str
    device_id: str

    # Component Scores
    velocity_score: int
    geo_score: int
    behaviour_score: int
    device_score: int

    # Final scoring 
    raw_score: int
    cluster_bonus: int
    final_score: int
    score_adjustment: int

    # Outputs
    decision: str
    decision_route: str
    llm_reasoning: str
    llm_questions: List[str]

    # Analytics / Telemetry
    signal_contributions: Dict[str, float]
    signal_trace: Dict[str, Any]
    reasoning_trace: Dict[str, Any]
    action_trace: Dict[str, Any]

    bank_notified: bool
    subscriber_alerted: bool
    audit_logged: bool
    edge_cases_handled: bool
    processing_time_ms: int
    adaptive_threshold: int
