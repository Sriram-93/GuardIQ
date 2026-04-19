from fastapi import APIRouter
from app.core.redis_client import redis_cache

router = APIRouter()

@router.get("/accuracy", tags=["Analytics"])
async def get_accuracy():
    stats = await redis_cache.get_json("simulation_stats")
    if stats:
        return stats
    return {
        "f1_score": 0.0,
        "precision": 0.0,
        "recall": 0.0,
        "confusion_matrix": {"TP": 0, "FP": 0, "FN": 0, "TN": 0}
    }
