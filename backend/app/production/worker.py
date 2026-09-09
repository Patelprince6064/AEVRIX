"""Worker pool with heartbeat, job claiming, and stale recovery."""
import asyncio
import logging
import os
import signal
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Coroutine, Dict, List, Optional

from sqlalchemy import and_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import get_settings
from backend.app.db.database import AsyncSessionLocal
from backend.app.db.models import WorkerDB, JobDB
from backend.app.production.queue import (
    PersistentJobQueue, get_job_queue, JobState, ACTIVE_STATES,
)

logger = logging.getLogger("nova.production.worker")
settings = get_settings()


class Worker:
    """A single worker that claims and executes jobs."""

    def __init__(self, worker_id: str, worker_type: str = "general"):
        self.worker_id = worker_id
        self.worker_type = worker_type
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._current_job_id: Optional[str] = None
        self._jobs_completed = 0
        self._jobs_failed = 0

    async def start(self, job_types: Optional[List[str]] = None) -> None:
        """Start the worker loop."""
        self._running = True
        await self._register()
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        self._task = asyncio.create_task(self._work_loop(job_types))
        logger.info("Worker %s started (type=%s)", self.worker_id, self.worker_type)

    async def stop(self) -> None:
        """Gracefully stop the worker."""
        self._running = False
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        await self._deregister()
        logger.info("Worker %s stopped", self.worker_id)

    async def _register(self) -> None:
        """Register worker in database."""
        now = datetime.now(tz=timezone.utc)
        worker = WorkerDB(
            id=self.worker_id,
            worker_type=self.worker_type,
            status="active",
            hostname=os.uname().nodename if hasattr(os, "uname") else os.environ.get("COMPUTERNAME", "unknown"),
            pid=os.getpid(),
            started_at=now,
            last_heartbeat=now,
        )
        async with AsyncSessionLocal() as session:
            existing = await session.execute(select(WorkerDB).where(WorkerDB.id == self.worker_id))
            if existing.scalar_one_or_none():
                await session.execute(
                    update(WorkerDB).where(WorkerDB.id == self.worker_id).values(
                        status="active", last_heartbeat=now, pid=os.getpid()
                    )
                )
            else:
                session.add(worker)
            await session.commit()

    async def _deregister(self) -> None:
        """Deregister worker from database."""
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(WorkerDB).where(WorkerDB.id == self.worker_id).values(status="stopped")
            )
            await session.commit()

    async def _heartbeat_loop(self) -> None:
        """Periodically update worker heartbeat."""
        while self._running:
            try:
                now = datetime.now(tz=timezone.utc)
                async with AsyncSessionLocal() as session:
                    await session.execute(
                        update(WorkerDB).where(WorkerDB.id == self.worker_id).values(
                            last_heartbeat=now,
                            current_job_id=self._current_job_id,
                            jobs_completed=self._jobs_completed,
                            jobs_failed=self._jobs_failed,
                        )
                    )
                    await session.commit()

                # Also heartbeat current job
                if self._current_job_id:
                    queue = get_job_queue()
                    await queue.heartbeat_job(self._current_job_id)

            except Exception as e:
                logger.warning("Worker %s heartbeat error: %s", self.worker_id, e)

            await asyncio.sleep(settings.WORKER_HEARTBEAT_INTERVAL)

    async def _work_loop(self, job_types: Optional[List[str]] = None) -> None:
        """Main work loop: claim jobs and execute them."""
        queue = get_job_queue()

        while self._running:
            try:
                job = await queue.claim_job(self.worker_id, job_types)
                if job:
                    self._current_job_id = job.id
                    try:
                        handler = queue._handlers.get(job.handler or job.job_type)
                        if not handler:
                            await queue.fail_job(job.id, f"No handler for job type '{job.job_type}'", "configuration_error")
                            self._jobs_failed += 1
                        else:
                            args = {}
                            kwargs = {}
                            try:
                                if job.args_json:
                                    import json
                                    args = json.loads(job.args_json)
                                if job.kwargs_json:
                                    import json
                                    kwargs = json.loads(job.kwargs_json)
                            except Exception:
                                pass

                            result = await handler(job, **kwargs)
                            await queue.complete_job(job.id, result)
                            self._jobs_completed += 1
                    except asyncio.CancelledError:
                        await queue.fail_job(job.id, "Worker shutdown", "cancelled")
                        self._jobs_failed += 1
                    except Exception as e:
                        await queue.fail_job(job.id, str(e), type(e).__name__)
                        self._jobs_failed += 1
                    finally:
                        self._current_job_id = None
                else:
                    await asyncio.sleep(settings.WORKER_POLL_INTERVAL)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Worker %s error: %s", self.worker_id, e)
                await asyncio.sleep(settings.WORKER_POLL_INTERVAL)


class WorkerPool:
    """Pool of workers that scale up and down."""

    def __init__(self, worker_count: int = 2, worker_type: str = "general"):
        self.worker_count = worker_count
        self.worker_type = worker_type
        self._workers: List[Worker] = []
        self._running = False

    async def start(self, job_types: Optional[List[str]] = None) -> None:
        """Start all workers in the pool."""
        self._running = True
        for i in range(self.worker_count):
            worker_id = f"worker-{self.worker_type}-{uuid.uuid4().hex[:8]}"
            worker = Worker(worker_id, self.worker_type)
            self._workers.append(worker)
            await worker.start(job_types)
        logger.info("Worker pool started: %d %s workers", self.worker_count, self.worker_type)

    async def stop(self) -> None:
        """Gracefully stop all workers."""
        self._running = False
        stop_tasks = [w.stop() for w in self._workers]
        await asyncio.gather(*stop_tasks, return_exceptions=True)
        self._workers.clear()
        logger.info("Worker pool stopped")

    @property
    def active_count(self) -> int:
        return len([w for w in self._workers if w._running])

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_workers": len(self._workers),
            "active_workers": self.active_count,
            "total_completed": sum(w._jobs_completed for w in self._workers),
            "total_failed": sum(w._jobs_failed for w in self._workers),
            "current_jobs": [w._current_job_id for w in self._workers if w._current_job_id],
        }


class WorkerRecovery:
    """Recover stale jobs from crashed workers."""

    @staticmethod
    async def recover_stale_jobs() -> int:
        """Find and requeue stale jobs."""
        queue = get_job_queue()
        stale_count = await queue.cleanup_stale_jobs()
        return stale_count

    @staticmethod
    async def get_stale_workers() -> List[Dict[str, Any]]:
        """Find workers with expired heartbeats."""
        threshold = datetime.now(tz=timezone.utc) - timedelta(seconds=settings.WORKER_STALE_THRESHOLD)
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(WorkerDB).where(
                    and_(
                        WorkerDB.status == "active",
                        WorkerDB.last_heartbeat < threshold,
                    )
                )
            )
            workers = result.scalars().all()
            return [
                {
                    "id": w.id,
                    "type": w.worker_type,
                    "last_heartbeat": w.last_heartbeat.isoformat() if w.last_heartbeat else None,
                    "current_job_id": w.current_job_id,
                }
                for w in workers
            ]

    @staticmethod
    async def cleanup_dead_workers() -> int:
        """Mark dead workers as stopped."""
        threshold = datetime.now(tz=timezone.utc) - timedelta(seconds=settings.WORKER_STALE_THRESHOLD)
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                update(WorkerDB).where(
                    and_(
                        WorkerDB.status == "active",
                        WorkerDB.last_heartbeat < threshold,
                    )
                ).values(status="stopped")
            )
            await session.commit()
            return result.rowcount


_pool: Optional[WorkerPool] = None


def get_worker_pool() -> WorkerPool:
    global _pool
    if _pool is None:
        _pool = WorkerPool(
            worker_count=settings.WORKER_COUNT,
            worker_type="general",
        )
    return _pool
