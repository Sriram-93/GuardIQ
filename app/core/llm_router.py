"""
app/core/llm_router.py – Smart LLM router.

Priority:
  1. AWS Bedrock (Claude 3.5 Sonnet)  — if both AWS creds are present
  2. Groq (Llama-3.3-70B)             — if GROQ_API_KEY is set
  3. RuntimeError                      — neither configured

The module exposes:
  - get_llm()             → BaseChatModel singleton
  - get_llm_with_fallback()  → chat model + automatic fallback wrapper
  - LLMRouter             → class for advanced use-cases (token counting, etc.)
"""

from __future__ import annotations

import warnings
from functools import lru_cache
from typing import Optional

import structlog
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage

from app.core.config import settings

log = structlog.get_logger(__name__)


# ── Provider loaders (lazy imports to avoid import errors if pkg missing) ──────

def _load_bedrock() -> BaseChatModel:
    """Build a ChatBedrock instance."""
    try:
        from langchain_aws import ChatBedrock
        import boto3

        session_kwargs: dict = {
            "region_name": settings.AWS_DEFAULT_REGION,
            "aws_access_key_id": settings.AWS_ACCESS_KEY_ID,
            "aws_secret_access_key": settings.AWS_SECRET_ACCESS_KEY,
        }
        if settings.AWS_SESSION_TOKEN:
            session_kwargs["aws_session_token"] = settings.AWS_SESSION_TOKEN

        boto_session = boto3.Session(**session_kwargs)
        bedrock_runtime = boto_session.client("bedrock-runtime")

        model = ChatBedrock(
            client=bedrock_runtime,
            model_id=settings.BEDROCK_MODEL_ID,
            model_kwargs={
                "temperature": settings.GROQ_TEMPERATURE,  # shared setting
                "max_tokens": settings.GROQ_MAX_TOKENS,
            },
            streaming=False,
        )

        log.info(
            "llm_router.provider_selected",
            provider="bedrock",
            model=settings.BEDROCK_MODEL_ID,
        )
        return model

    except ImportError as exc:
        raise RuntimeError(
            "langchain-aws is not installed. Run: pip install langchain-aws boto3"
        ) from exc
    except Exception as exc:
        log.error("llm_router.bedrock_init_failed", error=str(exc))
        raise


def _load_groq() -> BaseChatModel:
    """Build a ChatGroq instance."""
    try:
        from langchain_groq import ChatGroq

        if not settings.GROQ_API_KEY:
            raise RuntimeError(
                "GROQ_API_KEY is not set. "
                "Get a free key at https://console.groq.com/keys"
            )

        model = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model=settings.GROQ_MODEL_PRIMARY,
            temperature=settings.GROQ_TEMPERATURE,
            max_tokens=settings.GROQ_MAX_TOKENS,
            timeout=settings.GROQ_REQUEST_TIMEOUT,
            max_retries=2,
        )

        log.info(
            "llm_router.provider_selected",
            provider="groq",
            model=settings.GROQ_MODEL_PRIMARY,
        )
        return model

    except ImportError as exc:
        raise RuntimeError(
            "langchain-groq is not installed. Run: pip install langchain-groq"
        ) from exc


def _load_groq_fallback() -> BaseChatModel:
    """Smaller Groq model as a fallback (faster, lower cost)."""
    from langchain_groq import ChatGroq

    return ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model=settings.GROQ_MODEL_FALLBACK,
        temperature=settings.GROQ_TEMPERATURE,
        max_tokens=settings.GROQ_MAX_TOKENS,
        timeout=settings.GROQ_REQUEST_TIMEOUT,
        max_retries=2,
    )


# ── Router class ──────────────────────────────────────────────────────────────

class LLMRouter:
    """
    Centralised LLM provider management for GuardIQ.

    Attributes
    ----------
    primary : BaseChatModel
        The selected primary LLM (Bedrock or Groq primary).
    fallback : BaseChatModel | None
        Fallback model (Groq small model, or None if Bedrock is primary).
    provider : str
        Human-readable provider name.
    """

    def __init__(self):
        self._primary: Optional[BaseChatModel] = None
        self._fallback: Optional[BaseChatModel] = None
        self._provider: str = "uninitialized"
        self._initialize()

    def _initialize(self):
        if settings.USE_BEDROCK:
            try:
                self._primary = _load_bedrock()
                self._provider = "bedrock"
                # Keep Groq as fallback if key is also present
                if settings.GROQ_API_KEY:
                    try:
                        self._fallback = _load_groq_fallback()
                        log.info("llm_router.fallback_configured", provider="groq")
                    except Exception:
                        pass
                return
            except Exception as exc:
                log.warning(
                    "llm_router.bedrock_failed_fallback_to_groq",
                    error=str(exc),
                )

        # Groq path
        if settings.GROQ_API_KEY:
            self._primary = _load_groq()
            self._provider = "groq"
            try:
                self._fallback = _load_groq_fallback()
                log.info(
                    "llm_router.fallback_configured",
                    provider="groq",
                    model=settings.GROQ_MODEL_FALLBACK,
                )
            except Exception as exc:
                log.warning("llm_router.fallback_init_failed", error=str(exc))
            return

        # No LLM configured — warn loudly but don't crash at import time
        warnings.warn(
            "GuardIQ: No LLM provider configured. "
            "Set GROQ_API_KEY or AWS credentials in .env",
            RuntimeWarning,
            stacklevel=2,
        )
        log.warning("llm_router.no_provider_configured")

    @property
    def primary(self) -> BaseChatModel:
        if self._primary is None:
            raise RuntimeError(
                "No LLM provider is configured. "
                "Set GROQ_API_KEY or AWS_ACCESS_KEY_ID + AWS_SECRET_ACCESS_KEY."
            )
        return self._primary

    @property
    def fallback(self) -> Optional[BaseChatModel]:
        return self._fallback

    @property
    def provider(self) -> str:
        return self._provider

    def get_with_fallback(self) -> BaseChatModel:
        """
        Return the primary model.  If a fallback exists, chain them
        using LangChain's `.with_fallbacks()` so failures auto-recover.
        """
        if self._fallback is not None:
            return self.primary.with_fallbacks([self._fallback])
        return self.primary

    async def acheck_health(self) -> dict:
        """Send a minimal test message; return latency + provider info."""
        import time
        start = time.perf_counter()
        try:
            resp = await self.primary.ainvoke(
                [HumanMessage(content="Reply with the single word: OK")]
            )
            latency_ms = round((time.perf_counter() - start) * 1000, 1)
            return {
                "provider": self._provider,
                "model": getattr(resp, "response_metadata", {}).get("model", "unknown"),
                "latency_ms": latency_ms,
                "status": "healthy",
            }
        except Exception as exc:
            return {
                "provider": self._provider,
                "status": "unhealthy",
                "error": str(exc),
            }


# ── Module-level singleton ────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def _get_router() -> LLMRouter:
    return LLMRouter()


def get_llm() -> BaseChatModel:
    """Return the primary LLM (cached singleton)."""
    return _get_router().primary


def get_llm_with_fallback() -> BaseChatModel:
    """Return the primary LLM with automatic fallback chaining."""
    return _get_router().get_with_fallback()


def get_llm_router() -> LLMRouter:
    """Return the full LLMRouter singleton."""
    return _get_router()


# ── FastAPI dependency ────────────────────────────────────────────────────────

async def llm_dependency() -> BaseChatModel:
    """
    FastAPI dependency that injects the primary LLM with fallback.

    Usage::

        @router.post("/analyze")
        async def analyze(llm: BaseChatModel = Depends(llm_dependency)):
            ...
    """
    return get_llm_with_fallback()
