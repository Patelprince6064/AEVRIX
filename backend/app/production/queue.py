"""Database-backed persistent job queue with atomic claiming and retry."""
import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Coroutine, Dict, List, Optional

from sqlalchemy import and_, or_, select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import get_settings
from backend.app.db.database import AsyncSessionLocal
from backend.app.db.models import JobDB

logger = logging.getLogger("nova.production.queue")
settings = get_settings()


class JobPriority:
    CRITICAL = 100
    HIGH = 50
    NORMAL = 0
    LOW = -50


class JobState:
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
    STALE = "stale"
    DEAD_LETTER = "dead_letter"


TERMINAL_STATES = {JobState.COMPLETED, JobState.CANCELLED, JobState.DEAD_LETTER}
ACTIVE_STATES = {JobState.PENDING, JobState.QUEUED, JobState.RUNNING, JobState.WAITING, JobState.RETRYING}


class PersistentJobQueue:
    """Database-backed persistent job queue with atomic claiming."""

    def __init__(self):
        self._handlers: Dict[str, Callable[..., Coroutine]] = {}
        self._running_tasks: Dict[str, asyncio.Task] = {}

    def register_handler(self, job_type: str, handler: Callable[..., Coroutine]) -> None:
        self._handlers[job_type] = handler

    async def enqueue(
        self,
        job_type: str,
        user_id: str,
        args: Optional[Dict[str, Any]] = None,
        kwargs: Optional[Dict[str, Any]] = None,
        priority: int = JobPriority.NORMAL,
        max_attempts: int = 3,
        mission_id: Optional[str] = None,
        task_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Enqueue a new job. Returns job ID."""
        job_id = str(uuid.uuid4())
        now = datetime.now(tz=timezone.utc)

        # Check idempotency
        if idempotency_key:
            async with AsyncSessionLocal() as session:
                existing = await session.execute(
                    select(JobDB).where(JobDB.idempotency_key == idempotency_key)
                )
                existing_job = existing.scalar_one_or_none()
                if existing_job:
                    logger.info("Idempotent job found: %s", existing_job.id)
                    return existing_job.id

        job = JobDB(
            id=job_id,
            job_type=job_type,
            user_id=user_id,
            mission_id=mission_id,
            task_id=task_id,
            status=JobState.QUEUED,
            priority=priority,
            max_attempts=max_attempts,
            handler=job_type,
            args_json=json.dumps(args or {}),
            kwargs_json=json.dumps(kwargs or {}),
            idempotency_key=idempotency_key,
            metadata_json=json.dumps(metadata or {}),
            created_at=now,
        )

        async with AsyncSessionLocal() as session:
            session.add(job)
            await session.commit()
            logger.info("Job %s enqueued (type=%s, user=%s)", job_id, job_type, user_id)

        return job_id

    async def claim_job(self, worker_id: str, job_types: Optional[List[str]] = None) -> Optional[JobDB]:
        """Atomically claim the next available job. Returns None if no jobs available."""
        now = datetime.now(tz=timezone.utc)
        visibility_cutoff = now - timedelta(seconds=settings.JOB_VISIBILITY_TIMEOUT)

        async with AsyncSessionLocal() as session:
            # Build query for claimable jobs
            conditions = [
                JobDB.status.in_([JobState.QUEUED, JobState.RETRYING]),
                or_(JobDB.next_retry_at.is_(None), JobDB.next_retry_at <= now),
            ]
            if job_types:
                conditions.append(JobDB.job_type.in_(job_types))

            # Select highest priority job with FOR UPDATE SKIP LOCKED pattern
            # Using a subquery for atomic claim
            subq = (
                select(JobDB.id)
                .where(and_(*conditions))
                .order_by(JobDB.priority.desc(), JobDB.created_at.asc())
                .limit(1)
                .with_for_update(skip_locked=True)
            )

            result = await session.execute(subq)
            job_id_row = result.scalar_one_or_none()

            if not job_id_row:
                return None

            # Atomic update: only claim if still claimable
            now_utc = datetime.now(tz=timezone.utc)
            update_result = await session.execute(
                update(JobDB)
                .where(
                    and_(
                        JobDB.id == job_id_row,
                        JobDB.status.in_([JobState.QUEUED, JobState.RETRYING]),
                    )
                )
                .values(
                    status=JobState.RUNNING,
                    worker_id=worker_id,
                    started_at=now_utc,
                    heartbeat_at=now_utc,
                    attempt=JobDB.attempt + 1,
                )
            )

            if update_result.rowcount == 0:
                await session.commit()
                return None

            await session.commit()

            # Fetch the claimed job
            result = await session.execute(select(JobDB).where(JobDB.id == job_id_row))
            claimed_job = result.scalar_one()
            logger.info("Job %s claimed by worker %s", claimed_job.id, worker_id)
            return claimed_job

    async def complete_job(self, job_id: str, result: Optional[Dict[str, Any]] = None) -> None:
        """Mark a job as completed."""
        now = datetime.now(tz=timezone.utc)
        async with AsyncSessionLocal() as session:
            await session.execute(
                update(JobDB)
                .where(JobDB.id == job_id)
                .values(
                    status=JobState.COMPLETED,
                    completed_at=now,
                    result_json=json.dumps(result) if result else None,
                    worker_id=None,
                )
            )
            await session.commit()
        logger.info("Job %s completed", job_id)

    async def fail_job(self, job_id: str, error: str, error_type: Optional[str] = None) -> None:
        """Mark a job as failed and schedule retry if applicable."""
        now = datetime.now(tz=timezone.utc)
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(JobDB).where(JobDB.id == job_id))
            job = result.scalar_one_or_none()
            if not job:
                return

            if job.attempt < job.max_attempts:
                # Schedule retry with exponential backoff
                delay = min(
                    settings.JOB_RETRY_BACKOFF_BASE ** job.attempt,
                    settings.JOB_RETRY_MAX_DELAY,
                )
                next_retry = now + timedelta(seconds=delay)
                await session.execute(
                    update(JobDB)
                    .where(JobDB.id == job_id)
                    .values(
                        status=JobState.RETRYING,
                        error=error,
                        error_type=error_type,
                        next_retry_at=next_retry,
                        failed_at=now,
                        worker_id=None,
                    )
                )
                logger.info("Job %s retrying in %.1fs (attempt %d/%d)", job_id, delay, job.attempt, job.max_attempts)
            else:
                # Max attempts exceeded - dead letter
                await session.execute(
                    update(JobDB)
                    .where(JobDB.id == job_id)
                    .values(
                        status=JobState.DEAD_LETTER,
                        error=error,
                        error_type=error_type,
                        failed_at=now,
                        worker_id=None,
                    )
                )
                # Create dead letter record
                from backend.app.db.models import DeadLetterDB
                dl = DeadLetterDB(
                    job_id=job_id,
                    job_type=job.job_type,
                    user_id=job.user_id,
                    payload_json=job.args_json,
                    error=error,
                    error_type=error_type,
                    attempts=job.attempt,
                    failure_reason="max_retries_exceeded",
                )
                session.add(dl)
                logger.warning("Job %s moved to dead letter (attempt %d/%d)", job_id, job.attempt, job.max_attempts)

            await session.commit()

    async def heartbeat_job(self, job_id: str) -> bool:
        """Update job heartbeat. Returns False if job is no longer running."""
        now = datetime.now(tz=timezone.utc)
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                update(JobDB)
                .where(and_(JobDB.id == job_id, JobDB.status == JobState.RUNNING))
                .values(heartbeat_at=now)
            )
            await session.commit()
            return result.rowcount > 0

    async def cancel_job(self, job_id: str) -> bool:
        """Cancel a job."""
        now = datetime.now(tz=timezone.utc)
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                update(JobDB).where(
                    and_(JobDB.id == job_id, JobDB.status.in_([JobState.QUEUED, JobState.RETRYING, JobState.PENDING]))
                ).values(status=JobState.CANCELLED, completed_at=now)
            )
            await session.commit()
            return result.rowcount > 0

    async def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job details."""
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(JobDB).where(JobDB.id == job_id))
            job = result.scalar_one_or_none()
            if not job:
                return None
            return {
                "id": job.id,
                "job_type": job.job_type,
                "user_id": job.user_id,
                "status": job.status,
                "priority": job.priority,
                "attempt": job.attempt,
                "max_attempts": job.max_attempts,
                "worker_id": job.worker_id,
                "error": job.error,
                "created_at": job.created_at.isoformat() if job.created_at else None,
                "started_at": job.started_at.isoformat() if job.started_at else None,
                "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            }

    async def get_queue_depth(self) -> Dict[str, int]:
        """Get counts by status."""
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(JobDB.status, func.count(JobDB.id)).group_by(JobDB.status)
            )
            return {row[0]: row[1] for row in result.all()}

    async def cleanup_stale_jobs(self) -> int:
        """Mark jobs as stale if heartbeat expired."""
        now = datetime.now(tz=timezone.utc)
        stale_threshold = now - timedelta(seconds=settings.WORKER_STALE_THRESHOLD)
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                update(JobDB).where(
                    and_(
                        JobDB.status == JobState.RUNNING,
                        JobDB.heartbeat_at < stale_threshold,
                    )
                ).values(status=JobState.STALE, worker_id=None)
            )
            await session.commit()
            if result.rowcount > 0:
                logger.warning("Marked %d jobs as stale", result.rowcount)
            return result.rowcount

    async def cleanup_old_jobs(self) -> int:
        """Remove old completed/failed jobs."""
        cutoff = datetime.now(tz=timezone.utc) - timedelta(hours=settings.JOB_MAX_AGE_HOURS)
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(func.count(JobDB.id)).where(
                    and_(
                        JobDB.status.in_([JobState.COMPLETED, JobState.CANCELLED]),
                        JobDB.completed_at < cutoff,
                    )
                )
            )
            count = result.scalar() or 0
            if count > 0:
                from sqlalchemy import delete
                await session.execute(
                    delete(JobDB).where(
                        and_(
                            JobDB.status.in_([JobState.COMPLETED, JobState.CANCELLED]),
                            JobDB.completed_at < cutoff,
                        )
                    )
                )
                await session.commit()
                logger.info("Cleaned up %d old jobs", count)
            return count


_queue: Optional[PersistentJobQueue] = None


def get_job_queue() -> PersistentJobQueue:
    global _queue
    if _queue is None:
        _queue = PersistentJobQueue()
    return _queue
