from typing import Any, Dict, List
from pydantic import BaseModel

class DecisionResponse(BaseModel):
    decision: str
    risk_score: int
    raw_score: int
    score_adjustment: int
    cluster_bonus: int
    llm_reasoning: str
    agent_trace: List[str]
    bank_notified: bool
    processing_time_ms: int
    edge_cases_handled: bool
    signal_contributions: Dict[str, float]
