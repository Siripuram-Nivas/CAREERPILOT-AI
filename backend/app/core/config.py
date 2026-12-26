"""CareerPilot AI - Application Configuration.

Configuration is read from environment variables (optionally via a .env file
loaded by python-dotenv). No pydantic-settings dependency is required.
"""

from typing import List, Optional
from dotenv import load_dotenv
import os

# Load .env file if present (cwd of the backend process).
load_dotenv()


def get_env(
    key: str,
    default: Optional[str] = None,
    cast: type = str,
):
    """Get an environment variable with optional casting and default."""
    value = os.environ.get(key, default)
    if value is None:
        return default
    try:
        return cast(value)
    except (ValueError, TypeError):
        return value


def _get_bool(key: str, default: bool = False) -> bool:
    raw = os.environ.get(key)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _get_cors_origins() -> List[str]:
    raw = os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:5173,http://localhost:3000",
    )
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


class Settings:
    """Application configuration read from environment variables."""

    # MongoDB
    MONGODB_URI: str = get_env("MONGODB_URI", "mongodb://localhost:27017")
    DATABASE_NAME: str = get_env("DATABASE_NAME", "careerpilot")
    # Keep connection failures fast so the health endpoint answers promptly
    # even when MongoDB is down (milliseconds).
    MONGODB_SERVER_SELECTION_TIMEOUT_MS: int = get_env(
        "MONGODB_SERVER_SELECTION_TIMEOUT_MS", 3000, cast=int
    )

    # JWT Authentication.
    # JWT_SECRET intentionally has no hard-coded default. When it is empty,
    # app.core.security generates an ephemeral per-process secret and logs a
    # warning. Production deployments MUST set JWT_SECRET in the environment.
    JWT_SECRET: str = get_env("JWT_SECRET", "") or ""
    JWT_ALGORITHM: str = get_env("JWT_ALGORITHM", "HS256")
    # Phase 4: short-lived access tokens (15 min default) + rotating refresh
    # tokens (7 days default). Override via environment for deployments.
    ACCESS_TOKEN_EXPIRE_MINUTES: int = get_env(
        "ACCESS_TOKEN_EXPIRE_MINUTES", 15, cast=int
    )
    REFRESH_TOKEN_EXPIRE_DAYS: int = get_env(
        "REFRESH_TOKEN_EXPIRE_DAYS", 7, cast=int
    )
    # HttpOnly refresh cookie (Phase 6). Secure must be true behind HTTPS;
    # SameSite=lax for same-site/proxy deployments, "none" (+Secure) cross-site.
    COOKIE_SECURE: bool = _get_bool("COOKIE_SECURE", False)
    COOKIE_SAMESITE: str = (get_env("COOKIE_SAMESITE", "lax") or "lax").lower()
    REFRESH_COOKIE_NAME: str = get_env("REFRESH_COOKIE_NAME", "cp_refresh_token") or "cp_refresh_token"
    REFRESH_COOKIE_PATH: str = "/api/v1/auth"

    # Rate limiting (in-memory, single-instance; per-minute fixed windows)
    RATE_LIMIT_AUTH_PER_MINUTE: int = get_env("RATE_LIMIT_AUTH_PER_MINUTE", 10, cast=int)
    RATE_LIMIT_REFRESH_PER_MINUTE: int = get_env("RATE_LIMIT_REFRESH_PER_MINUTE", 20, cast=int)
    RATE_LIMIT_ASSESSMENT_PER_MINUTE: int = get_env("RATE_LIMIT_ASSESSMENT_PER_MINUTE", 20, cast=int)
    RATE_LIMIT_AI_PER_MINUTE: int = get_env("RATE_LIMIT_AI_PER_MINUTE", 20, cast=int)

    # RAG / LLM Configuration
    LLM_PROVIDER: str = get_env("LLM_PROVIDER", "local")
    LLM_API_KEY: Optional[str] = get_env("LLM_API_KEY", None)
    EMBEDDING_PROVIDER: str = get_env("EMBEDDING_PROVIDER", "huggingface")
    CHROMA_PERSIST_DIRECTORY: str = get_env(
        "CHROMA_PERSIST_DIRECTORY", "./chroma_db"
    )
    LLM_MODEL: str = get_env("LLM_MODEL", "gpt-4o-mini") or "gpt-4o-mini"
    RAG_TOP_K: int = get_env("RAG_TOP_K", 4, cast=int)
    # Admin key for POST /ai-coach/ingest; empty disables ingestion entirely.
    ADMIN_API_KEY: Optional[str] = get_env("ADMIN_API_KEY", None)

    # CORS
    CORS_ORIGINS: List[str] = _get_cors_origins()

    # Logging
    LOG_LEVEL: str = get_env("LOG_LEVEL", "INFO")


# Singleton instance
settings = Settings()
