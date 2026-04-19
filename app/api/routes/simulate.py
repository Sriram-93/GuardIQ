import random
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from redis.asyncio import Redis

from app.api.deps import get_db, get_redis, verify_api_key
from app.models.subscriber import Subscriber
from app.api.routes.swap import process_swap_request
from app.schemas.swap_request import SwapRequest
from app.core.redis_client import redis_cache

router = APIRouter()

@router.post("", tags=["Simulation"])
async def simulate_traffic(
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
    api_key: str = Depends(verify_api_key)
):
    # Fetch subscribers with their home locations
    result = await db.execute(select(Subscriber).limit(100))
    subscribers = result.scalars().all()
    if not subscribers:
        return {"error": "No subscribers found in database"}
        
    requests = []
    cities = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai", "Pune"]
    
    for _ in range(30):
        sub = random.choice(subscribers)
        # 20% chance of a "simulated fraud" (city mismatch)
        is_fraud_gt = random.random() < 0.2
        
        if is_fraud_gt:
            # Create an anomaly: set source city different from home city
            potential_cities = [c for c in cities if c != sub.home_city]
            request_city = random.choice(potential_cities) if potential_cities else "Unknown"
            request_circle = "UNKNOWN" # Triggers geo_anomaly -> hits the LLM grey zone
            request_source = "api" 
        else:
            # Normal request: matches home city
            request_city = sub.home_city
            request_circle = sub.home_circle
            request_source = "app"

        req = SwapRequest(
            msisdn=sub.msisdn,
            request_city=request_city,
            request_circle=request_circle,
            device_id=f"DEV_{random.randint(1000, 9999)}",
            request_source=request_source
        )
        requests.append((req, is_fraud_gt))
        
    results = []
    for req, is_fraud_gt in requests:
        res = await process_swap_request(request=req, db=db, redis=redis)
        # Align with decision field in response
        pred_is_fraud = res.decision == "FREEZE"
        results.append((pred_is_fraud, is_fraud_gt))
        
    # Calculate stats
    tp = sum(1 for p, t in results if p and t)
    fp = sum(1 for p, t in results if p and not t)
    fn = sum(1 for p, t in results if not p and t)
    tn = sum(1 for p, t in results if not p and not t)
    
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    
    stats = {
        "f1_score": f1_score,
        "precision": precision,
        "recall": recall,
        "confusion_matrix": {"TP": tp, "FP": fp, "FN": fn, "TN": tn}
    }
    
    await redis_cache.set_json("simulation_stats", stats)
    
    return {"message": "Simulation completed", "stats": stats}
