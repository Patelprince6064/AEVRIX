"""Production scaling API routes: health, metrics, jobs, workers, admin."""
import asyncio
import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select

from backend.app.auth.middleware import get_current_user
from backend.app.core.config import get_settings
from backend.app.db.database import AsyncSessionLocal
from backend.app.db.models import (
    JobDB, WorkerDB, DeadLetterDB, AuditTrailDB, MetricsDB, DistributedLockDB,
)
from backend.app.production.health import get_health_checker
from backend.app.production.metrics import get_metrics
from backend.app.production.queue import get_job_queue, JobState
from backend.app.production.worker import get_worker_pool, WorkerRecovery
from backend.app.production.locks import LockManager
from backend.app.production.backpressure import get_concurrency_limiter, get_quota_manager, get_backpressure

router = APIRouter(prefix="/production", tags=["Production"])
settings = get_settings()


# ─── Health Endpoints ───────────────────────────────────────────────────────

@router.get("/health/live")
async def liveness():
    """Liveness probe - is the process alive?"""
    checker = get_health_checker()
    return await checker.liveness()


@router.get("/health/ready")
async def readiness():
    """Readiness probe - is the service ready to accept traffic?"""
    checker = get_health_checker()
    result = await checker.readiness()
    if result["status"] == "not_ready":
        raise HTTPException(status_code=503, detail=result)
    return result


@router.get("/health/deep")
async def deep_health(user=Depends(get_current_user)):
    """Comprehensive health check (admin only)."""
    if user.get("role") not in ("admin", "super_admin"):
        raise HTTPException(status_code=403, detail="Admin access required")
    checker = get_health_checker()
    return await checker.deep_health()


# ─── Metrics Endpoints ──────────────────────────────────────────────────────

@router.get("/metrics")
async def get_metrics_endpoint(user=Depends(get_current_user)):
    """Get current metrics."""
    collector = get_metrics()
    return collector.get_all_metrics()


@router.get("/metrics/summary")
async def metrics_summary(user=Depends(get_current_user)):
    """Get metrics summary."""
    collector = get_metrics()
    return {
        "counters": {k: v for k, v in collector._counters.items()},
        "gauges": dict(collector._gauges),
        "histograms": {k: collector.get_histogram_stats(k) for k in collector._histograms},
    }


# ─── Queue Endpoints ────────────────────────────────────────────────────────

@router.get("/queue/depth")
async def queue_depth(user=Depends(get_current_user)):
    """Get queue depth by status."""
    queue = get_job_queue()
    return await queue.get_queue_depth()


@router.get("/queue/jobs")
async def list_jobs(
    status: Optional[str] = None,
    job_type: Optional[str] = None,
    user_id: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    user=Depends(get_current_user),
):
    """List jobs with filtering and pagination."""
    async with AsyncSessionLocal() as session:
        query = select(JobDB)
        count_query = select(func.count(JobDB.id))

        if status:
            query = query.where(JobDB.status == status)
            count_query = count_query.where(JobDB.status == status)
        if job_type:
            query = query.where(JobDB.job_type == job_type)
            count_query = count_query.where(JobDB.job_type == job_type)
        if user_id:
            query = query.where(JobDB.user_id == user_id)
            count_query = count_query.where(JobDB.user_id == user_id)

        # Total count
        total = (await session.execute(count_query)).scalar() or 0

        # Paginated results
        offset = (page - 1) * page_size
        query = query.order_by(JobDB.created_at.desc()).offset(offset).limit(page_size)
        result = await session.execute(query)
        jobs = result.scalars().all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "pages": (total + page_size - 1) // page_size,
            "jobs": [
                {
                    "id": j.id,
                    "job_type": j.job_type,
                    "user_id": j.user_id,
                    "status": j.status,
                    "priority": j.priority,
                    "attempt": j.attempt,
                    "worker_id": j.worker_id,
                    "error": j.error,
                    "created_at": j.created_at.isoformat() if j.created_at else None,
                    "started_at": j.started_at.isoformat() if j.started_at else None,
                    "completed_at": j.completed_at.isoformat() if j.completed_at else None,
                }
                for j in jobs
            ],
        }


@router.post("/queue/jobs/{job_id}/cancel")
async def cancel_job(job_id: str, user=Depends(get_current_user)):
    """Cancel a queued job."""
    queue = get_job_queue()
    cancelled = await queue.cancel_job(job_id)
    if not cancelled:
        raise HTTPException(status_code=404, detail="Job not found or not cancellable")
    return {"status": "cancelled", "job_id": job_id}


@router.get("/queue/jobs/{job_id}")
async def get_job(job_id: str, user=Depends(get_current_user)):
    """Get job details."""
    queue = get_job_queue()
    job = await queue.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


# ─── Worker Endpoints ───────────────────────────────────────────────────────

@router.get("/workers")
async def list_workers(user=Depends(get_current_user)):
    """List active workers."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(WorkerDB).order_by(WorkerDB.started_at.desc()))
        workers = result.scalars().all()
        return {
            "workers": [
                {
                    "id": w.id,
                    "type": w.worker_type,
                    "status": w.status,
                    "hostname": w.hostname,
                    "pid": w.pid,
                    "started_at": w.started_at.isoformat() if w.started_at else None,
                    "last_heartbeat": w.last_heartbeat.isoformat() if w.last_heartbeat else None,
                    "jobs_completed": w.jobs_completed,
                    "jobs_failed": w.jobs_failed,
                    "current_job_id": w.current_job_id,
                }
                for w in workers
            ]
        }


@router.get("/workers/stats")
async def worker_stats(user=Depends(get_current_user)):
    """Get worker pool statistics."""
    pool = get_worker_pool()
    return pool.get_stats()


@router.post("/workers/recover")
async def recover_workers(user=Depends(get_current_user)):
    """Recover stale jobs from crashed workers."""
    stale = await WorkerRecovery.recover_stale_jobs()
    cleaned = await WorkerRecovery.cleanup_dead_workers()
    return {
        "stale_jobs_recovered": stale,
        "dead_workers_cleaned": cleaned,
    }


# ─── Dead Letter Endpoints ──────────────────────────────────────────────────

@router.get("/dead-letter")
async def list_dead_letters(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    user=Depends(get_current_user),
):
    """List dead letter jobs."""
    async with AsyncSessionLocal() as session:
        count_query = select(func.count(DeadLetterDB.id))
        total = (await session.execute(count_query)).scalar() or 0

        query = (
            select(DeadLetterDB)
            .where(DeadLetterDB.resolved == False)
            .order_by(DeadLetterDB.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await session.execute(query)
        items = result.scalars().all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "items": [
                {
                    "id": dl.id,
                    "job_id": dl.job_id,
                    "job_type": dl.job_type,
                    "user_id": dl.user_id,
                    "error": dl.error,
                    "attempts": dl.attempts,
                    "failure_reason": dl.failure_reason,
                    "created_at": dl.created_at.isoformat() if dl.created_at else None,
                }
                for dl in items
            ],
        }


# ─── Lock Endpoints ─────────────────────────────────────────────────────────

@router.get("/locks")
async def list_locks(user=Depends(get_current_user)):
    """List active distributed locks."""
    locks = await LockManager.get_active_locks()
    return {"locks": locks}


@router.post("/locks/cleanup")
async def cleanup_locks(user=Depends(get_current_user)):
    """Clean up expired locks."""
    cleaned = await LockManager.cleanup_expired_locks()
    return {"cleaned": cleaned}


# ─── Concurrency & Backpressure ─────────────────────────────────────────────

@router.get("/concurrency")
async def concurrency_usage(user=Depends(get_current_user)):
    """Get concurrency limiter usage."""
    limiter = get_concurrency_limiter()
    return limiter.get_usage()


@router.get("/backpressure")
async def backpressure_stats(user=Depends(get_current_user)):
    """Get backpressure statistics."""
    bp = get_backpressure()
    return bp.get_stats()


@router.get("/quotas/{target_user_id}")
async def user_quotas(target_user_id: str, user=Depends(get_current_user)):
    """Get user quota usage."""
    qm = get_quota_manager()
    return qm.get_usage(target_user_id)


# ─── Audit Trail ────────────────────────────────────────────────────────────

@router.get("/audit")
async def list_audit_trail(
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    user_id: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    user=Depends(get_current_user),
):
    """List audit trail entries."""
    async with AsyncSessionLocal() as session:
        query = select(AuditTrailDB)
        count_query = select(func.count(AuditTrailDB.id))

        if entity_type:
            query = query.where(AuditTrailDB.entity_type == entity_type)
            count_query = count_query.where(AuditTrailDB.entity_type == entity_type)
        if entity_id:
            query = query.where(AuditTrailDB.entity_id == entity_id)
            count_query = count_query.where(AuditTrailDB.entity_id == entity_id)
        if user_id:
            query = query.where(AuditTrailDB.user_id == user_id)
            count_query = count_query.where(AuditTrailDB.user_id == user_id)

        total = (await session.execute(count_query)).scalar() or 0
        query = query.order_by(AuditTrailDB.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await session.execute(query)
        entries = result.scalars().all()

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "entries": [
                {
                    "id": e.id,
                    "event_type": e.event_type,
                    "entity_type": e.entity_type,
                    "entity_id": e.entity_id,
                    "user_id": e.user_id,
                    "action": e.action,
                    "request_id": e.request_id,
                    "created_at": e.created_at.isoformat() if e.created_at else None,
                }
                for e in entries
            ],
        }


# ─── System Info ────────────────────────────────────────────────────────────

@router.get("/system")
async def system_info(user=Depends(get_current_user)):
    """Get system information."""
    import platform
    import os

    return {
        "version": "1.0.0",
        "phase": 23,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "pid": os.getpid(),
        "environment": settings.APP_ENV,
        "features": {
            "worker_enabled": settings.WORKER_ENABLED,
            "scheduler_enabled": settings.SCHEDULER_ENABLED,
            "missions_enabled": settings.MISSIONS_ENABLED,
            "metrics_enabled": settings.METRICS_ENABLED,
            "backpressure_enabled": settings.BACKPRESSURE_ENABLED,
            "health_check_enabled": settings.HEALTH_CHECK_ENABLED,
        },
    }
