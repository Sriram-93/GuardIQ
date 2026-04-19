from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List

from app.api.deps import get_db, verify_api_key
from app.models.swap_request import SwapRequest

router = APIRouter()

@router.get("/decisions", tags=["Analytics"])
async def get_decisions(
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Fetch the latest 50 decisions from the database."""
    result = await db.execute(
        select(SwapRequest)
        .order_by(SwapRequest.created_at.desc())
        .limit(50)
    )
    decisions = result.scalars().all()
    # Correct contract: {"decisions": [...]}
    return {"decisions": decisions}

@router.get("/stats", tags=["Analytics"])
async def get_stats(
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    """Fetch real-time statistics from the database."""
    total_result = await db.execute(select(func.count(SwapRequest.id)))
    total_count = total_result.scalar() or 0
    
    fraud_result = await db.execute(
        select(func.count(SwapRequest.id))
        .where(SwapRequest.status == "BLOCKED")
    )
    fraud_count = fraud_result.scalar() or 0
    
    fraud_rate = (fraud_count / total_count) if total_count > 0 else 0
    
    return {
        "fraud_rate": float(fraud_rate),
        "total_requests": total_count,
        "total_fraud": fraud_count,
        "active_threshold": 85,  # Placed in settings or redis normally
        "f1_score": 0.0  # Settled by accuracy endpoint
    }
