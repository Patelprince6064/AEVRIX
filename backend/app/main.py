"""AEVRIX Agent FastAPI Main Application."""
import sys
import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager

# Ensure root workspace is in sys.path so 'backend' and 'agent' packages are importable.
# This must be done BEFORE importing any local packages so that linters and the
# runtime both resolve them from the same root.
workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if workspace_root not in sys.path:
    sys.path.insert(0, workspace_root)

from fastapi import FastAPI, HTTPException, Request, status  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402

from backend.app.api.routes import api_router  # noqa: E402
from backend.app.core.config import get_settings  # noqa: E402
from backend.app.core.logging import logger  # noqa: E402
from backend.app.db.database import init_db  # noqa: E402

settings = get_settings()


class RateLimiter:
    """Simple in-memory rate limiter."""

    def __init__(self):
        self.requests: dict[str, list[float]] = defaultdict(list)
        if settings.APP_ENV == "development":
            self.limits = {
                "login": (60, 60),
                "register": (60, 60),
                "chat": (120, 60),
                "default": (500, 60),
            }
        else:
            self.limits = {
                "login": (10, 60),
                "register": (10, 60),
                "chat": (60, 60),
                "default": (200, 60),
            }

    def is_rate_limited(self, key: str, endpoint: str = "default") -> bool:
        now = time.time()
        max_requests, window = self.limits.get(endpoint, self.limits["default"])

        self.requests[key] = [t for t in self.requests[key] if now - t < window]

        if len(self.requests[key]) >= max_requests:
            return True

        self.requests[key].append(now)
        return False


rate_limiter = RateLimiter()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Initializing AEVRIX Agent Backend...")
    await init_db()

    # Initialize default roles
    from backend.app.db.database import AsyncSessionLocal
    from backend.app.auth.service import AuthService
    async with AsyncSessionLocal() as session:
        auth_service = AuthService(session)
        await auth_service.initialize_roles()

    # Initialize Phase 16 system skills
    try:
        from backend.app.skills.registry import get_skill_registry
        from backend.app.skills.builtin.skills import get_builtin_skills
        registry = get_skill_registry()
        async with AsyncSessionLocal() as session:
            for skill in get_builtin_skills():
                existing = await registry.get_skill(skill.id, session)
                if not existing:
                    success, _, errors = await registry.register_skill(skill, session)
                    if success:
                        logger.info("Registered system skill: %s", skill.slug)
                    else:
                        logger.warning("Failed to register system skill %s: %s", skill.slug, errors)
    except Exception as e:
        logger.warning("System skills initialization skipped: %s", e)

    # Start artifact expiration cleanup task
    import asyncio

    async def _artifact_cleanup_task():
        """Periodically clean up expired artifacts."""
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                from backend.app.services.artifact_service import ArtifactService
                from backend.app.db.database import AsyncSessionLocal
                from backend.app.db.models import ArtifactDB
                from sqlalchemy import select
                from datetime import datetime, timezone

                async with AsyncSessionLocal() as session:
                    now = datetime.now(tz=timezone.utc)
                    query = select(ArtifactDB).where(
                        ArtifactDB.expires_at.isnot(None),
                        ArtifactDB.expires_at < now,
                        ArtifactDB.status != "deleted",
                    )
                    result = await session.execute(query)
                    expired = result.scalars().all()
                    for artifact in expired:
                        artifact.status = "expired"
                        from backend.app.artifacts.storage import ArtifactStorage
                        storage = ArtifactStorage()
                        storage.delete(artifact.user_id, artifact.id, artifact.filename)
                    if expired:
                        await session.commit()
                        logger.info("Cleaned up %d expired artifacts", len(expired))
            except Exception as e:
                logger.warning("Artifact cleanup error: %s", e)

    asyncio.create_task(_artifact_cleanup_task())

    # Start scheduler engine
    if settings.SCHEDULER_ENABLED:
        from backend.app.scheduler.engine import get_scheduler_engine
        scheduler = get_scheduler_engine()
        scheduler.start()

    # Start mission engine
    if settings.MISSIONS_ENABLED:
        from backend.app.mission.service import get_mission_service
        mission_svc = get_mission_service()
        mission_svc.start()

    logger.info(f"AEVRIX Backend ready on {settings.APP_HOST}:{settings.APP_PORT} (Env: {settings.APP_ENV})")
    yield
    # Shutdown mission engine
    if settings.MISSIONS_ENABLED:
        try:
            from backend.app.mission.service import get_mission_service
            get_mission_service().stop()
        except Exception:
            pass
    # Shutdown scheduler engine
    if settings.SCHEDULER_ENABLED:
        try:
            from backend.app.scheduler.engine import get_scheduler_engine
            get_scheduler_engine().stop()
        except Exception:
            pass
    logger.info("AEVRIX Backend shutting down...")


app = FastAPI(
    title="AEVRIX Agent API",
    description="Backend API and Agent orchestration platform for AEVRIX Agent.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if (settings.DEBUG or settings.APP_ENV == "development") else None,
    redoc_url="/redoc" if (settings.DEBUG or settings.APP_ENV == "development") else None,
)

@app.get("/", tags=["Root"])
async def root():
    """Root endpoint for status check."""
    return {
        "service": "AEVRIX Agent API",
        "version": "1.0.0",
        "status": "online",
        "docs_url": "/docs" if (settings.DEBUG or settings.APP_ENV == "development") else None,
    }


@app.get("/health", tags=["Health"])
async def health_check_root():
    """Top-level health check endpoint."""
    return {
        "status": "ok",
        "service": "aevrix-backend",
        "version": "1.0.0",
    }


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_middleware(request: Request, call_next):
    """Security middleware: rate limiting, request IDs, timing."""
    start_time = time.perf_counter()
    request_id = os.urandom(8).hex()

    # Rate limiting
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{request.url.path}"

    endpoint_type = "default"
    if "/auth/login" in request.url.path:
        endpoint_type = "login"
    elif "/auth/register" in request.url.path:
        endpoint_type = "register"
    elif "/chat" in request.url.path:
        endpoint_type = "chat"

    if rate_limiter.is_rate_limited(rate_key, endpoint_type):
        return JSONResponse(
            status_code=429,
            content={"error": {"code": "RATE_LIMITED", "message": "Too many requests"}},
            headers={"Retry-After": "60"},
        )

    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000

    response.headers["X-Request-ID"] = request_id
    response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

    return response


# Structured Error Handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with structured response format."""
    if isinstance(exc.detail, dict):
        error_body = exc.detail
    else:
        error_body = {"code": "HTTP_ERROR", "message": str(exc.detail)}

    return JSONResponse(
        status_code=exc.status_code,
        content={"error": error_body},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors."""
    errors = exc.errors()
    msg = errors[0]["msg"] if errors else "Invalid request data."
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": msg,
                "details": exc.errors(),
            }
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle uncaught exceptions."""
    logger.exception(f"Global unhandled error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected server error occurred.",
            }
        },
    )


# Mount API Routes
app.include_router(api_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host=settings.APP_HOST, port=settings.APP_PORT, reload=True)
