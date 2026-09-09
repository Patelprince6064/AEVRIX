"""Health checks: liveness and readiness probes."""
import time
import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import text

from backend.app.core.config import get_settings
from backend.app.db.database import AsyncSessionLocal

logger = logging.getLogger("nova.production.health")
settings = get_settings()


class HealthChecker:
    """Production health checking system."""

    def __init__(self):
        self._start_time = datetime.now(tz=timezone.utc)

    async def liveness(self) -> Dict[str, Any]:
        """Liveness probe - is the process alive?"""
        return {
            "status": "alive",
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "uptime_seconds": (datetime.now(tz=timezone.utc) - self._start_time).total_seconds(),
        }

    async def readiness(self) -> Dict[str, Any]:
        """Readiness probe - is the service ready to accept requests?"""
        checks = {}
        overall = "ready"

        # Database check (required)
        try:
            async with AsyncSessionLocal() as session:
                start = time.perf_counter()
                await session.execute(text("SELECT 1"))
                db_ms = (time.perf_counter() - start) * 1000
                checks["database"] = {"status": "ok", "latency_ms": round(db_ms, 2)}
        except Exception as e:
            checks["database"] = {"status": "error", "message": str(e)}
            overall = "not_ready"

        # Worker pool check (optional)
        try:
            from backend.app.production.worker import get_worker_pool
            pool = get_worker_pool()
            checks["workers"] = {
                "status": "ok" if pool.active_count > 0 else "degraded",
                "active_workers": pool.active_count,
                "stats": pool.get_stats(),
            }
        except Exception as e:
            checks["workers"] = {"status": "error", "message": str(e)}

        # Queue check (optional)
        try:
            from backend.app.production.queue import get_job_queue
            queue = get_job_queue()
            depth = await queue.get_queue_depth()
            checks["queue"] = {
                "status": "ok",
                "depth": depth,
            }
        except Exception as e:
            checks["queue"] = {"status": "error", "message": str(e)}

        # Scheduler check (optional)
        if settings.SCHEDULER_ENABLED:
            try:
                from backend.app.scheduler.engine import get_scheduler_engine
                scheduler = get_scheduler_engine()
                checks["scheduler"] = {
                    "status": "ok" if scheduler._running else "stopped",
                }
            except Exception as e:
                checks["scheduler"] = {"status": "error", "message": str(e)}

        # Mission engine check (optional)
        if settings.MISSIONS_ENABLED:
            try:
                from backend.app.mission.service import get_mission_service
                mission_svc = get_mission_service()
                checks["missions"] = {
                    "status": "ok" if mission_svc._running else "stopped",
                }
            except Exception as e:
                checks["missions"] = {"status": "error", "message": str(e)}

        return {
            "status": overall,
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "checks": checks,
        }

    async def deep_health(self) -> Dict[str, Any]:
        """Comprehensive health check for admin use."""
        readiness = await self.readiness()

        # Add additional metrics
        try:
            from backend.app.db.models import JobDB, WorkerDB
            from sqlalchemy import func, select

            async with AsyncSessionLocal() as session:
                # Job counts by status
                job_counts = await session.execute(
                    select(JobDB.status, func.count(JobDB.id)).group_by(JobDB.status)
                )
                jobs = {row[0]: row[1] for row in job_counts.all()}

                # Active workers
                worker_counts = await session.execute(
                    select(WorkerDB.status, func.count(WorkerDB.id)).group_by(WorkerDB.status)
                )
                workers = {row[0]: row[1] for row in worker_counts.all()}

                readiness["metrics"] = {
                    "jobs": jobs,
                    "workers": workers,
                }
        except Exception as e:
            readiness["metrics"] = {"error": str(e)}

        return readiness


_health_checker: Optional[HealthChecker] = None


def get_health_checker() -> HealthChecker:
    global _health_checker
    if _health_checker is None:
        _health_checker = HealthChecker()
    return _health_checker
