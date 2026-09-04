"""Health check endpoint."""
import time
from fastapi import APIRouter
from sqlalchemy import text

from backend.app.db.database import AsyncSessionLocal
from backend.app.core.config import get_settings

router = APIRouter(tags=["Health"])
settings = get_settings()


@router.get("/health", response_model=dict)
async def health_check():
    """Health check endpoint to verify backend service readiness."""
    health_status = {
        "status": "ok",
        "service": "aevrix-backend",
        "version": "1.0.0",
        "environment": settings.APP_ENV,
        "checks": {},
    }

    # Database check
    try:
        async with AsyncSessionLocal() as session:
            start = time.perf_counter()
            await session.execute(text("SELECT 1"))
            db_ms = (time.perf_counter() - start) * 1000
            health_status["checks"]["database"] = {
                "status": "ok",
                "latency_ms": round(db_ms, 2),
            }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["checks"]["database"] = {
            "status": "error",
            "message": "Database connection failed",
        }

    # LLM provider check (non-critical)
    try:
        if settings.LLM_API_KEY and settings.LLM_PROVIDER != "mock":
            health_status["checks"]["llm"] = {
                "status": "configured",
                "provider": settings.LLM_PROVIDER,
                "model": settings.LLM_MODEL,
            }
        else:
            health_status["checks"]["llm"] = {
                "status": "mock_mode",
                "provider": settings.LLM_PROVIDER,
            }
    except Exception:
        health_status["checks"]["llm"] = {"status": "unknown"}

    return health_status
