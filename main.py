"""
GuardIQ – SIM Swap Fraud Prevention Agent
main.py – FastAPI application entry point
"""

from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager

import structlog
import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Histogram, make_asgi_app

from app.core.config import settings
from app.core.database import close_db, init_db
from app.core.redis_client import close_redis, init_redis
from app.core.logging_config import configure_logging

# ── Router imports ────────────────────────────────────────────────────────────
# Routers are registered after they are created in later phases.
# Import guards: each router module will be created in subsequent phases.
try:
    from app.api.v1.router import api_router_v1
    _V1_ROUTER_AVAILABLE = True
except ImportError:
    _V1_ROUTER_AVAILABLE = False

# ── Structured logger ─────────────────────────────────────────────────────────
configure_logging()
log = structlog.get_logger(__name__)

# ── Prometheus metrics ────────────────────────────────────────────────────────
REQUEST_COUNT = Counter(
    "guardiq_http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"],
)
REQUEST_LATENCY = Histogram(
    "guardiq_http_request_duration_seconds",
    "HTTP request latency",
    ["method", "endpoint"],
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)


# ── Lifespan ──────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage startup/shutdown of shared resources."""
    log.info("guardiq.startup", version=settings.APP_VERSION, env=settings.APP_ENV)

    # Initialise infrastructure connections
    await init_db()
    await init_redis()

    log.info("guardiq.ready", host=settings.APP_HOST, port=settings.APP_PORT)
    yield

    # Graceful shutdown
    log.info("guardiq.shutdown", message="Closing connections…")
    await close_redis()
    await close_db()
    log.info("guardiq.shutdown", message="Done.")


# ── Application factory ───────────────────────────────────────────────────────
def create_application() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        description=(
            "AI-powered SIM Swap Fraud Prevention agent built with "
            "LangGraph + LangChain + Groq LLM. "
            "Cognizant Technoverse 2026."
        ),
        version=settings.APP_VERSION,
        docs_url="/docs" if settings.APP_DEBUG else None,
        redoc_url="/redoc" if settings.APP_DEBUG else None,
        openapi_url="/openapi.json" if settings.APP_DEBUG else None,
        lifespan=lifespan,
    )

    # ── Middleware stack (order matters – outermost first) ────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS_LIST,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # ── Request ID + latency middleware ───────────────────────────────────────
    @app.middleware("http")
    async def request_middleware(request: Request, call_next) -> Response:
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        request.state.start_time = time.perf_counter()

        # Bind context for structured logs
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
        )

        response: Response = await call_next(request)

        elapsed = time.perf_counter() - request.state.start_time

        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.url.path,
            status_code=response.status_code,
        ).inc()
        REQUEST_LATENCY.labels(
            method=request.method,
            endpoint=request.url.path,
        ).observe(elapsed)

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{elapsed:.4f}s"

        log.info(
            "http.request",
            status_code=response.status_code,
            duration_ms=round(elapsed * 1000, 2),
        )
        return response

    # ── Prometheus metrics endpoint ───────────────────────────────────────────
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)

    # ── API routers ───────────────────────────────────────────────────────────
    if _V1_ROUTER_AVAILABLE:
        app.include_router(api_router_v1, prefix="/api/v1")

    # ── Health & readiness endpoints ──────────────────────────────────────────
    @app.get("/health", tags=["Observability"], summary="Liveness probe")
    async def health_check():
        return {"status": "ok", "service": settings.APP_NAME, "version": settings.APP_VERSION}

    @app.get("/ready", tags=["Observability"], summary="Readiness probe")
    async def readiness_check():
        from app.core.database import check_db_connection
        from app.core.redis_client import check_redis_connection

        db_ok = await check_db_connection()
        redis_ok = await check_redis_connection()

        status = "ready" if (db_ok and redis_ok) else "degraded"
        code = 200 if status == "ready" else 503
        return JSONResponse(
            status_code=code,
            content={
                "status": status,
                "checks": {
                    "database": "ok" if db_ok else "error",
                    "redis": "ok" if redis_ok else "error",
                },
            },
        )

    # ── Global exception handler ──────────────────────────────────────────────
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        log.error(
            "unhandled_exception",
            error=str(exc),
            path=request.url.path,
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={
                "detail": "Internal server error",
                "request_id": getattr(request.state, "request_id", None),
            },
        )

    return app


app = create_application()


# ── Development entry point ───────────────────────────────────────────────────
if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.APP_HOST,
        port=settings.APP_PORT,
        reload=settings.APP_DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
        access_log=False,  # Handled by our middleware
    )
