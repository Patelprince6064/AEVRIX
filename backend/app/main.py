"""AEVRIX Agent FastAPI Main Application."""
import asyncio
import signal
import sys
import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager

# Ensure root workspace is in sys.path so 'backend' and 'agent' packages are importable.
workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if workspace_root not in sys.path:
    sys.path.insert(0, workspace_root)

from fastapi import FastAPI, HTTPException, Request, status  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse, FileResponse  # noqa: E402

from backend.app.api.routes import api_router  # noqa: E402
from backend.app.core.config import get_settings  # noqa: E402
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

# Application state for graceful shutdown
_app_state = {
    "shutdown_event": asyncio.Event(),
    "active_requests": 0,
    "starting_up": True,
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager with production startup/shutdown."""
    from backend.app.core.logging import logger

    logger.info("=== AEVRIX Backend Starting (Phase 23: Production Scaling) ===")

    # Log LLM configuration (never log API keys)
    logger.info("--- LLM Configuration ---")
    logger.info("  LLM Provider: %s", settings.LLM_PROVIDER)
    logger.info("  LLM Model:    %s", settings.LLM_MODEL)
    logger.info("  LLM Base URL: %s", settings.LLM_BASE_URL or "(default)")
    logger.info("  LLM API Key:  %s", "***configured***" if settings.LLM_API_KEY else "***MISSING***")
    if settings.LLM_PROVIDER == "openai" and not settings.LLM_API_KEY:
        logger.warning("  WARNING: LLM_PROVIDER='openai' but LLM_API_KEY is empty! LLM calls will fall back to mock.")
    if not settings.LLM_MODEL:
        logger.error("  ERROR: LLM_MODEL is empty! This will cause API failures.")
    logger.info("-------------------------")

    # 0. Production Configuration Pre-Flight Validation
    from backend.app.core.validate_env import validate_environment
    env_report = validate_environment()
    for warn in env_report.warnings:
        logger.warning("Config Warning: %s", warn)
    if not env_report.is_valid:
        for err in env_report.errors:
            logger.error("Config Error: %s", err)
        if settings.APP_ENV in ("production", "prod"):
            raise RuntimeError("Critical production configuration errors detected. Refusing to boot with insecure settings.")

    # ── Startup Phase ──────────────────────────────────────────────────────

    # 1. Initialize database
    logger.info("Step 1/8: Initializing database...")
    await init_db()

    # 2. Initialize default roles
    logger.info("Step 2/8: Initializing auth roles...")
    from backend.app.db.database import AsyncSessionLocal
    from backend.app.auth.service import AuthService
    async with AsyncSessionLocal() as session:
        auth_service = AuthService(session)
        await auth_service.initialize_roles()

    # 3. Initialize system skills
    logger.info("Step 3/8: Initializing system skills...")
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

    # 4. Startup recovery
    if settings.HEALTH_CHECK_ENABLED:
        logger.info("Step 4/8: Running startup recovery...")
        from backend.app.production.recovery import get_startup_recovery
        recovery = get_startup_recovery()
        recovery_results = await recovery.recover()
        logger.info("Recovery: %s", recovery_results)

    # 5. Start metrics collector
    if settings.METRICS_ENABLED:
        logger.info("Step 5/8: Starting metrics collector...")
        from backend.app.production.metrics import get_metrics
        metrics = get_metrics()
        metrics.start()

    # 6. Start worker pool
    if settings.WORKER_ENABLED:
        logger.info("Step 6/8: Starting worker pool...")
        from backend.app.production.worker import get_worker_pool
        pool = get_worker_pool()
        await pool.start()

    # 7. Start scheduler engine
    if settings.SCHEDULER_ENABLED:
        logger.info("Step 7/8: Starting scheduler engine...")
        from backend.app.scheduler.engine import get_scheduler_engine
        scheduler = get_scheduler_engine()
        scheduler.start()

    # 8. Start mission engine
    if settings.MISSIONS_ENABLED:
        logger.info("Step 8/8: Starting mission engine...")
        from backend.app.mission.service import get_mission_service
        mission_svc = get_mission_service()
        mission_svc.start()

    _app_state["starting_up"] = False
    logger.info("=== AEVRIX Backend Ready (Phase 23: Production Scaling) ===")
    logger.info("Environment: %s | Host: %s:%s", settings.APP_ENV, settings.APP_HOST, settings.APP_PORT)

    # ── Yield to Application ───────────────────────────────────────────────
    yield

    # ── Graceful Shutdown Phase ────────────────────────────────────────────
    logger.info("=== AEVRIX Backend Shutting Down ===")
    _app_state["shutdown_event"].set()

    # 1. Stop accepting new work
    logger.info("Shutdown: Stopping acceptance of new work...")

    # 2. Stop mission engine
    if settings.MISSIONS_ENABLED:
        try:
            logger.info("Shutdown: Stopping mission engine...")
            from backend.app.mission.service import get_mission_service
            get_mission_service().stop()
        except Exception as e:
            logger.warning("Shutdown: Mission engine stop error: %s", e)

    # 3. Stop scheduler engine
    if settings.SCHEDULER_ENABLED:
        try:
            logger.info("Shutdown: Stopping scheduler engine...")
            from backend.app.scheduler.engine import get_scheduler_engine
            get_scheduler_engine().stop()
        except Exception as e:
            logger.warning("Shutdown: Scheduler engine stop error: %s", e)

    # 4. Stop worker pool (drain active jobs)
    if settings.WORKER_ENABLED:
        try:
            logger.info("Shutdown: Stopping worker pool...")
            from backend.app.production.worker import get_worker_pool
            pool = get_worker_pool()
            await asyncio.wait_for(pool.stop(), timeout=settings.WORKER_SHUTDOWN_TIMEOUT)
        except asyncio.TimeoutError:
            logger.warning("Shutdown: Worker pool stop timed out after %.1fs", settings.WORKER_SHUTDOWN_TIMEOUT)
        except Exception as e:
            logger.warning("Shutdown: Worker pool stop error: %s", e)

    # 5. Stop metrics
    if settings.METRICS_ENABLED:
        try:
            from backend.app.production.metrics import get_metrics
            get_metrics().stop()
        except Exception:
            pass

    # 6. Wait for active requests to drain
    if _app_state["active_requests"] > 0:
        logger.info("Shutdown: Waiting for %d active requests to complete...", _app_state["active_requests"])
        drain_start = time.time()
        while _app_state["active_requests"] > 0:
            if time.time() - drain_start > settings.GRACEFUL_SHUTDOWN_TIMEOUT:
                logger.warning("Shutdown: Timed out waiting for active requests")
                break
            await asyncio.sleep(0.1)

    # 7. Release distributed locks
    try:
        from backend.app.production.locks import LockManager
        cleaned = await LockManager.cleanup_expired_locks()
        logger.info("Shutdown: Cleaned %d locks", cleaned)
    except Exception:
        pass

    # 8. Close database connections
    try:
        from backend.app.db.database import engine
        await engine.dispose()
        logger.info("Shutdown: Database connections closed")
    except Exception:
        pass

    logger.info("=== AEVRIX Backend Shutdown Complete ===")


app = FastAPI(
    title="AEVRIX Agent API",
    description="Backend API and Agent orchestration platform for AEVRIX Agent.",
    version="1.0.0",
    lifespan=lifespan,
    redirect_slashes=False,
    docs_url="/docs" if (settings.DEBUG or settings.APP_ENV == "development") else None,
    redoc_url="/redoc" if (settings.DEBUG or settings.APP_ENV == "development") else None,
)

frontend_dist = os.path.abspath(os.path.join(workspace_root, "frontend", "dist"))


@app.get("/", tags=["Root"])
async def root(request: Request):
    """Root endpoint for status check or frontend SPA."""
    index_file = os.path.join(frontend_dist, "index.html")
    accept = request.headers.get("accept", "")
    if os.path.isfile(index_file) and "text/html" in accept:
        return FileResponse(index_file)
    return {
        "service": "AEVRIX Agent API",
        "version": "1.0.0",
        "phase": 23,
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
        "phase": 23,
    }


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def production_middleware(request: Request, call_next):
    """Production middleware: rate limiting, request IDs, timing, backpressure."""
    start_time = time.perf_counter()
    _app_state["active_requests"] += 1

    # Generate request ID
    import os
    request_id = os.urandom(8).hex()

    # Set structured logging context
    from backend.app.production.logging_config import set_request_context, reset_request_context
    tokens = set_request_context(request_id=request_id)

    try:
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

        # Check backpressure
        from backend.app.production.backpressure import get_backpressure
        bp = get_backpressure()
        if not bp.should_accept():
            bp.record_reject()
            return JSONResponse(
                status_code=503,
                content={"error": {"code": "OVERLOADED", "message": "System under load, please retry"}},
                headers={"Retry-After": "30"},
            )
        bp.record_accept()

        response = await call_next(request)
        duration_ms = (time.perf_counter() - start_time) * 1000

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time"] = f"{duration_ms:.2f}ms"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["X-Powered-By"] = "AEVRIX-Phase23"

        # Record metrics
        from backend.app.production.metrics import get_metrics
        collector = get_metrics()
        collector.increment("http_requests_total", labels={"path": request.url.path, "method": request.method})
        collector.histogram("http_request_duration_ms", duration_ms)
        if response.status_code >= 400:
            collector.increment("http_errors_total", labels={"path": request.url.path, "status": str(response.status_code)})

        return response

    except Exception as e:
        duration_ms = (time.perf_counter() - start_time) * 1000
        from backend.app.production.metrics import get_metrics
        collector = get_metrics()
        collector.increment("http_errors_total", labels={"path": request.url.path, "error": type(e).__name__})
        raise
    finally:
        _app_state["active_requests"] -= 1
        reset_request_context(tokens)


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
    from backend.app.core.logging import logger
    logger.exception("Global unhandled error: %s", str(exc))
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

# Mount Frontend Static Assets & Single Page Application (when dist exists)
from fastapi.staticfiles import StaticFiles

if os.path.exists(frontend_dist) and os.path.exists(os.path.join(frontend_dist, "index.html")):
    assets_dir = os.path.join(frontend_dist, "assets")
    if os.path.exists(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API endpoint not found")
        file_path = os.path.join(frontend_dist, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(frontend_dist, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host=settings.APP_HOST, port=settings.APP_PORT, reload=True)
