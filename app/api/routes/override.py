import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.api.deps import get_db, verify_api_key
from app.models.swap_request import SwapRequest
from app.models.override_log import OverrideLog

router = APIRouter()

@router.post("/{id}/override", tags=["Analytics"])
async def override_decision(
    id: str,
    db: AsyncSession = Depends(get_db),
    api_key: str = Depends(verify_api_key)
):
    try:
        req_id = uuid.UUID(id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid request ID format")

    result = await db.execute(select(SwapRequest).where(SwapRequest.id == req_id))
    swap_request = result.scalar_one_or_none()
    
    if not swap_request:
        raise HTTPException(status_code=404, detail="SwapRequest not found")

    original_decision = swap_request.status
    new_decision = "APPROVE"
    
    if original_decision == new_decision:
        return {"message": "Already approved", "id": id, "new_status": new_decision}
        
    swap_request.status = new_decision
    
    override_log = OverrideLog(
        swap_request_id=req_id,
        override_type="APPROVE",
        original_decision=original_decision,
        original_risk_score=swap_request.risk_score,
        new_decision=new_decision,
        analyst_id="api_override",
        reason_code="customer_confirmed",
        justification="Manual override initiated via API",
    )
    
    db.add(override_log)
    await db.commit()

    return {"message": "Success", "id": id, "new_status": new_decision}
