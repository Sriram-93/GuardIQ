"""
app/core/config.py – Application settings via pydantic-settings.
All values read from environment variables / .env file.
"""

from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

from pydantic import AnyUrl, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ───────────────────────────────────────────
    APP_NAME: str = "GuardIQ"
    APP_ENV: str = "development"
    APP_VERSION: str = "1.0.0"
    APP_DEBUG: bool = True
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    SECRET_KEY: str = Field(..., min_length=32)
    API_KEY: str = Field(default="dev_secret_key_12345", min_length=16)
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:5173"

    # ── PostgreSQL ────────────────────────────────────────────
    POSTGRES_USER: str = Field(default="guardiq")
    POSTGRES_PASSWORD: str = Field(default="guardiq_secret")
    POSTGRES_DB: str = Field(default="guardiq_db")
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://guardiq:guardiq_secret@localhost:5432/guardiq_db"
    )

    # SQLAlchemy pool config
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800  # 30 min
    DB_ECHO: bool = False

    # ── Redis ─────────────────────────────────────────────────
    REDIS_PASSWORD: str = Field(default="redis_secret")
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_URL: str = Field(default="redis://:redis_secret@localhost:6379/0")

    REDIS_TTL_SHORT: int = 300     # 5 min
    REDIS_TTL_MEDIUM: int = 3600   # 1 hr
    REDIS_TTL_LONG: int = 86400    # 24 hr
    REDIS_MAX_CONNECTIONS: int = 20

    # ── Groq LLM ──────────────────────────────────────────────
    GROQ_API_KEY: Optional[str] = None
    GROQ_MODEL_PRIMARY: str = "llama-3.3-70b-versatile"
    GROQ_MODEL_FALLBACK: str = "llama3-8b-8192"
    GROQ_TEMPERATURE: float = Field(0.1, ge=0.0, le=2.0)
    GROQ_MAX_TOKENS: int = Field(2048, ge=1, le=32768)
    GROQ_REQUEST_TIMEOUT: int = 30

    # ── AWS Bedrock ───────────────────────────────────────────
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_SESSION_TOKEN: Optional[str] = None
    AWS_DEFAULT_REGION: str = "us-east-1"
    BEDROCK_MODEL_ID: str = "anthropic.claude-3-5-sonnet-20241022-v2:0"
    BEDROCK_FALLBACK_MODEL_ID: str = "amazon.titan-text-express-v1"

    # ── LangGraph ─────────────────────────────────────────────
    LANGGRAPH_CHECKPOINT_BACKEND: str = "postgres"
    LANGGRAPH_MAX_RECURSION: int = 25
    LANGGRAPH_TIMEOUT_SECONDS: int = 120

    # ── Fraud Thresholds ──────────────────────────────────────
    RISK_SCORE_LOW: int = 30
    RISK_SCORE_MEDIUM: int = 60
    RISK_SCORE_HIGH: int = 80
    RISK_SCORE_CRITICAL: int = 95
    AUTO_BLOCK_THRESHOLD: int = 85
    HUMAN_REVIEW_THRESHOLD: int = 60

    # ── Rate Limiting ─────────────────────────────────────────
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 60
    RATE_LIMIT_BURST: int = 10

    # ── Observability ─────────────────────────────────────────
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    OTEL_ENABLED: bool = False
    OTEL_EXPORTER_OTLP_ENDPOINT: str = "http://localhost:4317"

    # ── Derived / computed ────────────────────────────────────
    @property
    def ALLOWED_ORIGINS_LIST(self) -> List[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]

    @property
    def USE_BEDROCK(self) -> bool:
        """Use AWS Bedrock when both AWS credentials are present."""
        return bool(self.AWS_ACCESS_KEY_ID and self.AWS_SECRET_ACCESS_KEY)

    @property
    def IS_PRODUCTION(self) -> bool:
        return self.APP_ENV.lower() == "production"

    # ── Validators ────────────────────────────────────────────
    @field_validator("APP_ENV")
    @classmethod
    def validate_env(cls, v: str) -> str:
        allowed = {"development", "staging", "production"}
        if v.lower() not in allowed:
            raise ValueError(f"APP_ENV must be one of {allowed}")
        return v.lower()

    @field_validator("LOG_LEVEL")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in allowed:
            raise ValueError(f"LOG_LEVEL must be one of {allowed}")
        return upper

    @model_validator(mode="after")
    def validate_llm_credentials(self) -> "Settings":
        """At least one LLM provider must be configured."""
        if not self.USE_BEDROCK and not self.GROQ_API_KEY:
            # Allow startup without keys (useful for local DB-only testing)
            # but emit a warning – handled in llm_router.py
            pass
        return self

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.IS_PRODUCTION:
            if self.API_KEY == "dev_secret_key_12345":
                raise ValueError("API_KEY must be changed from default in production")
            if self.POSTGRES_PASSWORD == "guardiq_secret":
                raise ValueError("POSTGRES_PASSWORD must be changed from default in production")
            if self.REDIS_PASSWORD == "redis_secret":
                raise ValueError("REDIS_PASSWORD must be changed from default in production")
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings singleton."""
    return Settings()


# Module-level singleton for convenience imports
settings: Settings = get_settings()
