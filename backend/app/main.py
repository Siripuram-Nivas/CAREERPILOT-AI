"""CareerPilot AI - Main FastAPI Application."""

import logging
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.ai_coach import router as ai_coach_router
from app.api.v1.ai_lab import router as ai_lab_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.assessments import router as assessments_router
from app.api.v1.auth import router as auth_router
from app.api.v1.careers import router as careers_router
from app.api.v1.profile import router as profile_router
from app.api.v1.progress import router as progress_router
from app.api.v1.recommendations import router as recommendations_router
from app.api.v1.roadmaps import router as roadmaps_router
from app.api.v1.skill_gaps import router as skill_gaps_router
from app.api.v1.skills import router as skills_router
from app.api.v1.users import router as users_router
from app.core.config import settings
from app.database.connection import close_mongodb_client, init_db, ping_database

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle for MongoDB."""
    logger.info("Starting up CareerPilot AI application")
    if not (settings.JWT_SECRET or "").strip():
        logger.warning("JWT_SECRET is not set: using ephemeral secret (sessions die on restart)")
    if (settings.LLM_PROVIDER or "").lower() == "openai" and not settings.LLM_API_KEY:
        logger.warning("LLM_PROVIDER=openai but LLM_API_KEY is unset: extractive fallback will be used")
    if not settings.ADMIN_API_KEY:
        logger.info("ADMIN_API_KEY unset: RAG ingestion endpoint is disabled")
    if not settings.COOKIE_SECURE:
        logger.info("COOKIE_SECURE is false (appropriate for local HTTP dev only)")
    initialized = await init_db()
    if initialized:
        logger.info("MongoDB connection verified and indexes ensured")
    else:
        logger.warning(
            "MongoDB is unavailable; starting in degraded mode. "
            "Database-backed endpoints will return 503 until MongoDB is reachable."
        )

    try:
        yield
    finally:
        logger.info("Shutting down CareerPilot AI application")
        close_mongodb_client()


app = FastAPI(
    title="CareerPilot AI",
    description="AI-Based Intelligent Career Guidance and Planning System",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS (allowed origins from CORS_ORIGINS env var)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "X-Request-ID", "X-CareerPilot-Request"],
    expose_headers=["X-Request-ID"],
)


# ---------------------------------------------------------------------------
# Request ID + structured access logging (no auth headers/tokens/body logged)
# ---------------------------------------------------------------------------

@app.middleware("http")
async def request_context_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid4().hex
    request.state.request_id = request_id
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration_ms = (time.perf_counter() - started) * 1000
        logger.exception(
            "request_id=%s method=%s path=%s status=500 duration_ms=%.2f error_category=unhandled",
            request_id,
            request.method,
            request.url.path,
            duration_ms,
        )
        raise
    duration_ms = (time.perf_counter() - started) * 1000
    response.headers["X-Request-ID"] = request_id
    logger.info(
        "request_id=%s method=%s path=%s status=%s duration_ms=%.2f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


# ---------------------------------------------------------------------------
# Consistent error envelopes
# ---------------------------------------------------------------------------

_STATUS_CODES = {
    400: "ERR_BAD_REQUEST",
    401: "ERR_UNAUTHORIZED",
    403: "ERR_FORBIDDEN",
    404: "ERR_NOT_FOUND",
    405: "ERR_METHOD_NOT_ALLOWED",
    409: "ERR_CONFLICT",
    422: "ERR_VALIDATION",
    429: "ERR_RATE_LIMITED",
    503: "ERR_DATABASE_UNAVAILABLE",
}


def _error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details=None,
    headers=None,
) -> JSONResponse:
    error = {"code": code, "message": message}
    if details is not None:
        error["details"] = details
    response_headers = dict(headers or {})
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        response_headers["X-Request-ID"] = request_id
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "error": error},
        headers=response_headers or None,
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    detail = exc.detail
    code = _STATUS_CODES.get(exc.status_code, "ERR_HTTP")
    if isinstance(detail, dict):
        code = detail.get("code", code)
        message = detail.get("message", "Request failed")
        details = detail.get("details")
    else:
        message = str(detail) if detail else "Request failed"
        details = None
    return _error_response(
        request,
        exc.status_code,
        code,
        message,
        details=details,
        headers=getattr(exc, "headers", None),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [
        {
            "field": ".".join(str(part) for part in error.get("loc", []) if part != "body"),
            "message": error.get("msg", "Invalid value"),
            "type": error.get("type", "value_error"),
        }
        for error in exc.errors()
    ]
    return _error_response(
        request,
        status.HTTP_422_UNPROCESSABLE_ENTITY,
        "ERR_VALIDATION",
        "Validation failed",
        details=details,
    )


@app.exception_handler(PyMongoError)
async def database_exception_handler(request: Request, exc: PyMongoError):
    logger.error(
        "request_id=%s database error category=%s",
        getattr(request.state, "request_id", None),
        type(exc).__name__,
    )
    return _error_response(
        request,
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "ERR_DATABASE_UNAVAILABLE",
        "Database service unavailable",
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.error(
        "request_id=%s unhandled error category=%s",
        getattr(request.state, "request_id", None),
        type(exc).__name__,
        exc_info=True,
    )
    return _error_response(
        request,
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "ERR_INTERNAL",
        "An internal error occurred",
    )


# ---------------------------------------------------------------------------
# Routers (existing prefixes preserved)
# ---------------------------------------------------------------------------

app.include_router(auth_router, prefix="/api/v1/auth")
app.include_router(profile_router, prefix="/api/v1/profile")
app.include_router(users_router, prefix="/api/v1/users")
app.include_router(careers_router, prefix="/api/v1/careers")
app.include_router(skills_router, prefix="/api/v1/skills")
app.include_router(recommendations_router, prefix="/api/v1/recommendations")
app.include_router(skill_gaps_router, prefix="/api/v1/skill-gaps")
app.include_router(roadmaps_router, prefix="/api/v1/roadmaps")
app.include_router(assessments_router, prefix="/api/v1/assessments")
app.include_router(progress_router, prefix="/api/v1/progress")
app.include_router(analytics_router, prefix="/api/v1/analytics")
app.include_router(ai_coach_router, prefix="/api/v1/ai-coach")
app.include_router(ai_lab_router, prefix="/api/v1/ai-lab")


# ---------------------------------------------------------------------------
# Root and health
# ---------------------------------------------------------------------------

@app.get("/", tags=["root"])
async def root():
    """Root endpoint returning basic application info."""
    return {
        "message": "CareerPilot AI - Intelligent Career Guidance System",
        "version": "1.0.0",
        "status": "operational",
    }


@app.get("/api/v1/health", tags=["root"])
async def health_check():
    """Health check based on a real MongoDB ping.

    Reports ``connected`` only when the ping actually succeeded; otherwise
    reports ``disconnected`` and overall status ``degraded``.
    """
    connected = await ping_database()
    db_status = "connected" if connected else "disconnected"
    return {
        "status": "healthy" if connected else "degraded",
        "application": "CareerPilot AI",
        "database": {
            "status": db_status,
            "name": settings.DATABASE_NAME,
        },
    }


@app.get("/api/v1/health/live", tags=["root"])
async def liveness_check():
    """Liveness: process is up (no dependency checks)."""
    return {"status": "ok", "application": "CareerPilot AI"}


@app.get("/api/v1/health/ready", tags=["root"])
async def readiness_check():
    """Readiness: MongoDB reachable; reports vector-store + LLM config status.

    LLM/vector-store absence does not fail readiness for core deterministic
    features, but is reported explicitly. No secrets are exposed.
    """
    from fastapi.responses import JSONResponse

    connected = await ping_database()
    try:
        from app.ai_engine.rag.ingest import index_stats

        stats = index_stats()
        vector = {"available": stats["chunks"] > 0, "indexed_chunks": stats["chunks"], "indexed_documents": stats["documents"]}
    except Exception:
        vector = {"available": False, "indexed_chunks": 0, "indexed_documents": 0}
    llm_configured = bool((settings.LLM_PROVIDER or "").lower() == "openai" and settings.LLM_API_KEY)
    body = {
        "status": "ready" if connected else "not_ready",
        "database": {"status": "connected" if connected else "disconnected", "name": settings.DATABASE_NAME},
        "vector_store": vector,
        "llm": {"provider": (settings.LLM_PROVIDER or "local").lower(), "configured": llm_configured},
    }
    return JSONResponse(status_code=200 if connected else 503, content=body)
