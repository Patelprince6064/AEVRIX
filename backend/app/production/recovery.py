"""Startup recovery and stale job handling."""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from backend.app.core.config import get_settings

logger = logging.getLogger("nova.production.recovery")
settings = get_settings()


class StartupRecovery:
    """Handle recovery of stale jobs and interrupted work on startup."""

    def __init__(self):
        self._recovered_count = 0
        self._recovery_errors = []

    async def recover(self) -> Dict[str, Any]:
        """Run all startup recovery procedures."""
        logger.info("Starting startup recovery...")
        results = {
            "stale_jobs_recovered": 0,
            "dead_workers_cleaned": 0,
            "expired_locks_cleaned": 0,
            "errors": [],
        }

        # 1. Clean expired distributed locks
        try:
            from backend.app.production.locks import LockManager
            cleaned = await LockManager.cleanup_expired_locks()
            results["expired_locks_cleaned"] = cleaned
            if cleaned > 0:
                logger.info("Cleaned %d expired locks", cleaned)
        except Exception as e:
            results["errors"].append(f"lock_cleanup: {e}")
            logger.warning("Lock cleanup failed: %s", e)

        # 2. Detect and clean dead workers
        try:
            from backend.app.production.worker import WorkerRecovery
            cleaned = await WorkerRecovery.cleanup_dead_workers()
            results["dead_workers_cleaned"] = cleaned
            if cleaned > 0:
                logger.info("Cleaned %d dead workers", cleaned)
        except Exception as e:
            results["errors"].append(f"worker_cleanup: {e}")
            logger.warning("Worker cleanup failed: %s", e)

        # 3. Recover stale jobs (requeue or mark as stale)
        try:
            from backend.app.production.queue import get_job_queue
            queue = get_job_queue()
            stale = await queue.cleanup_stale_jobs()
            results["stale_jobs_recovered"] = stale
            if stale > 0:
                logger.info("Recovered %d stale jobs", stale)
        except Exception as e:
            results["errors"].append(f"job_recovery: {e}")
            logger.warning("Job recovery failed: %s", e)

        # 4. Recover interrupted missions
        try:
            if settings.MISSIONS_ENABLED:
                from backend.app.db.database import AsyncSessionLocal
                from backend.app.db.models import MissionDB
                from sqlalchemy import select, update

                async with AsyncSessionLocal() as session:
                    # Find missions that were running when server crashed
                    result = await session.execute(
                        select(MissionDB).where(MissionDB.status == "running")
                    )
                    running_missions = result.scalars().all()
                    for mission in running_missions:
                        # Mark as needing recovery - the mission service will handle it
                        logger.info("Found interrupted mission %s (was running)", mission.id)
                    results["interrupted_missions"] = len(running_missions)
        except Exception as e:
            results["errors"].append(f"mission_recovery: {e}")
            logger.warning("Mission recovery check failed: %s", e)

        # 5. Validate scheduler state
        try:
            if settings.SCHEDULER_ENABLED:
                from backend.app.db.database import AsyncSessionLocal
                from backend.app.db.models import ScheduledTaskDB
                from sqlalchemy import select

                async with AsyncSessionLocal() as session:
                    result = await session.execute(
                        select(ScheduledTaskDB).where(ScheduledTaskDB.status == "running")
                    )
                    running_tasks = result.scalars().all()
                    for task in running_tasks:
                        logger.info("Found interrupted scheduled task %s", task.id)
                    results["interrupted_scheduled_tasks"] = len(running_tasks)
        except Exception as e:
            results["errors"].append(f"scheduler_recovery: {e}")
            logger.warning("Scheduler recovery check failed: %s", e)

        self._recovered_count = sum(v for k, v in results.items() if isinstance(v, int))
        self._recovery_errors = results["errors"]

        if results["errors"]:
            logger.warning("Recovery completed with %d errors", len(results["errors"]))
        else:
            logger.info("Startup recovery completed successfully")

        return results

    def get_status(self) -> Dict[str, Any]:
        return {
            "recovered_items": self._recovered_count,
            "errors": self._recovery_errors,
        }


_recovery: Optional[StartupRecovery] = None


def get_startup_recovery() -> StartupRecovery:
    global _recovery
    if _recovery is None:
        _recovery = StartupRecovery()
    return _recovery
