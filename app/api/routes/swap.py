import time
from typing import Any, Dict
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from redis.asyncio import Redis

from app.schemas.swap_request import SwapRequest as SwapRequestSchema
from app.schemas.decision_response import DecisionResponse
from app.agent.graph import guardiq_graph
from app.api.deps import get_db, get_redis
from app.models.swap_request import SwapRequest as SwapRequestDB
from app.models.subscriber import Subscriber
from sqlalchemy import select

router = APIRouter()

@router.post("/swap-request", response_model=DecisionResponse, tags=["Swap"])
async def process_swap_request(
    request: SwapRequestSchema,
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis)
):
    start_time = time.perf_counter()
    
    # 0. Fetch subscriber to ensure real ID mapping
    sub_result = await db.execute(select(Subscriber).where(Subscriber.msisdn == request.msisdn))
    subscriber = sub_result.scalar_one_or_none()
    
    initial_state = {
        "msisdn": request.msisdn,
        "request_city": request.request_city,
        "request_circle": request.request_circle,
        "device_id": request.device_id,
        "velocity_score": 0,
        "geo_score": 0,
        "behaviour_score": 0,
        "device_score": 0,
        "raw_score": 0,
        "cluster_bonus": 0,
        "final_score": 0,
        "score_adjustment": 0,
        "decision": "",
        "decision_route": "",
        "llm_reasoning": "",
        "llm_questions": [],
        "signal_contributions": {},
        "signal_trace": {},
        "reasoning_trace": {},
        "action_trace": {},
        "bank_notified": False,
        "subscriber_alerted": False,
        "audit_logged": False,
        "edge_cases_handled": False,
        "processing_time_ms": 0,
        "adaptive_threshold": 0
    }
    
    final_state = await guardiq_graph.ainvoke(initial_state)
    
    duration_ms = int((time.perf_counter() - start_time) * 1000)
    
    # Combine traces
    agent_trace = []
    if final_state.get("signal_trace"):
        agent_trace.append(f"Signals: {final_state['signal_trace']}")
    if final_state.get("reasoning_trace"):
        agent_trace.append(f"Reasoning: {final_state['reasoning_trace']}")
    if final_state.get("action_trace"):
        agent_trace.append(f"Action: {final_state['action_trace']}")
        
    decision = final_state.get("decision", "Unknown")
    risk_score = final_state.get("final_score", 0)

    # 1. Persist to Database if subscriber exists
    if subscriber:
        db_request = SwapRequestDB(
            subscriber_id=subscriber.id,
            msisdn=request.msisdn,
            request_city=request.request_city,
            request_circle=request.request_circle,
            device_id=request.device_id,
            request_channel=request.request_source or "api",
            status="BLOCKED" if decision == "FREEZE" else "APPROVED",
            risk_score=float(risk_score),
            auto_decision=decision,
            auto_decision_reason=final_state.get("llm_reasoning", ""),
        )
        db.add(db_request)
        await db.commit()

        # 2. Update Redis Velocity ZSET
        await redis.zadd(f"swap_history:{request.msisdn}", {str(time.time()): time.time()})
        # Set a 24-hour TTL for the history
        await redis.expire(f"swap_history:{request.msisdn}", 86400)

    return DecisionResponse(
        decision=decision,
        risk_score=risk_score,
        raw_score=final_state.get("raw_score", 0),
        score_adjustment=final_state.get("score_adjustment", 0),
        cluster_bonus=final_state.get("cluster_bonus", 0),
        llm_reasoning=final_state.get("llm_reasoning", ""),
        agent_trace=agent_trace,
        bank_notified=final_state.get("bank_notified", False),
        processing_time_ms=duration_ms,
        edge_cases_handled=final_state.get("edge_cases_handled", False),
        signal_contributions=final_state.get("signal_contributions", {})
    )
