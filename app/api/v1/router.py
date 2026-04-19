from fastapi import APIRouter

from app.api.routes import swap, simulate, accuracy, bank_bridge, dashboard, override

api_router_v1 = APIRouter()

# POST /api/v1/api/swap-request or /api/v1/swap-request (we'll just use what's in router)
api_router_v1.include_router(swap.router)
api_router_v1.include_router(simulate.router, prefix="/simulate")
api_router_v1.include_router(accuracy.router, prefix="/stats")
api_router_v1.include_router(bank_bridge.router)
api_router_v1.include_router(dashboard.router)
api_router_v1.include_router(override.router, prefix="/decisions")
