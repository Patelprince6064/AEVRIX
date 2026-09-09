"""Backpressure, concurrency limits, and user quotas."""
import asyncio
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional

from backend.app.core.config import get_settings

logger = logging.getLogger("nova.production.backpressure")
settings = get_settings()


class ConcurrencyLimiter:
    """Semaphore-based concurrency limiter for different job types."""

    def __init__(self):
        self._limiters: Dict[str, asyncio.Semaphore] = {
            "jobs": asyncio.Semaphore(settings.MAX_CONCURRENT_JOBS),
            "missions": asyncio.Semaphore(settings.MAX_CONCURRENT_MISSIONS),
            "browser": asyncio.Semaphore(settings.MAX_CONCURRENT_BROWSER_JOBS),
            "python": asyncio.Semaphore(settings.MAX_CONCURRENT_PYTHON_JOBS),
            "artifacts": asyncio.Semaphore(settings.MAX_CONCURRENT_ARTIFACT_JOBS),
            "embeddings": asyncio.Semaphore(settings.MAX_CONCURRENT_EMBEDDING_JOBS),
            "web_requests": asyncio.Semaphore(settings.MAX_CONCURRENT_WEB_REQUESTS),
            "llm_calls": asyncio.Semaphore(settings.MAX_CONCURRENT_LLM_CALLS),
        }
        self._active: Dict[str, int] = defaultdict(int)

    async def acquire(self, resource: str) -> bool:
        """Acquire a slot for the given resource."""
        limiter = self._limiters.get(resource)
        if not limiter:
            return True
        acquired = limiter.locked()
        if acquired and settings.BACKPRESSURE_ENABLED:
            return False
        await limiter.acquire()
        self._active[resource] += 1
        return True

    def release(self, resource: str) -> None:
        """Release a slot for the given resource."""
        limiter = self._limiters.get(resource)
        if limiter:
            try:
                limiter.release()
                self._active[resource] = max(0, self._active[resource] - 1)
            except ValueError:
                pass

    def get_usage(self) -> Dict[str, Dict[str, int]]:
        """Get current usage of all resources."""
        usage = {}
        for name, limiter in self._limiters.items():
            usage[name] = {
                "active": self._active[name],
                "limit": limiter._value if hasattr(limiter, "_value") else 0,
            }
        return usage

    async def __aenter__(self, resource: str = "jobs"):
        await self.acquire(resource)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.release("jobs")


class UserQuotaManager:
    """Per-user resource quota enforcement."""

    def __init__(self):
        self._usage: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self._windows: Dict[str, datetime] = {}

    def check_quota(self, user_id: str, quota_type: str) -> bool:
        """Check if user is within quota. Returns True if allowed."""
        if not settings.BACKPRESSURE_ENABLED:
            return True

        usage = self._usage[user_id][quota_type]
        limit = self._get_limit(quota_type)

        if usage >= limit:
            logger.warning("User %s exceeded quota: %s (%.1f/%.1f)", user_id, quota_type, usage, limit)
            return False
        return True

    def record_usage(self, user_id: str, quota_type: str, amount: float = 1.0) -> None:
        """Record resource usage for a user."""
        self._usage[user_id][quota_type] += amount

    def reset_usage(self, user_id: str, quota_type: Optional[str] = None) -> None:
        """Reset user quota usage."""
        if quota_type:
            self._usage[user_id][quota_type] = 0.0
        else:
            self._usage[user_id].clear()

    def get_usage(self, user_id: str) -> Dict[str, Dict[str, float]]:
        """Get user quota usage."""
        usage = self._usage.get(user_id, {})
        result = {}
        for quota_type, used in usage.items():
            limit = self._get_limit(quota_type)
            result[quota_type] = {
                "used": used,
                "limit": limit,
                "remaining": max(0, limit - used),
                "percent": (used / limit * 100) if limit > 0 else 0,
            }
        return result

    def _get_limit(self, quota_type: str) -> float:
        limits = {
            "active_missions": settings.QUOTA_MAX_ACTIVE_MISSIONS,
            "daily_tasks": settings.QUOTA_MAX_DAILY_TASKS,
            "file_storage_mb": settings.QUOTA_MAX_FILE_STORAGE_MB,
            "concurrent_jobs": settings.QUOTA_MAX_CONCURRENT_JOBS,
            "artifact_size_mb": settings.QUOTA_MAX_ARTIFACT_SIZE_MB,
            "browser_actions": settings.QUOTA_MAX_BROWSER_ACTIONS,
            "python_runtime": settings.QUOTA_MAX_PYTHON_RUNTIME_SECONDS,
            "llm_calls": settings.QUOTA_MAX_LLM_CALLS_PER_HOUR,
        }
        return limits.get(quota_type, float("inf"))


class BackpressureManager:
    """System-wide backpressure management."""

    def __init__(self):
        self._rejected = 0
        self._accepted = 0

    def should_accept(self) -> bool:
        """Check if system should accept new work."""
        if not settings.BACKPRESSURE_ENABLED:
            return True

        total = self._accepted + self._rejected
        if total == 0:
            return True

        reject_rate = self._rejected / total
        if reject_rate >= settings.BACKPRESSURE_REJECT_THRESHOLD:
            logger.warning("Backpressure active: reject rate %.1f%%", reject_rate * 100)
            return False
        return True

    def record_accept(self) -> None:
        self._accepted += 1

    def record_reject(self) -> None:
        self._rejected += 1

    def get_stats(self) -> Dict[str, int]:
        return {
            "accepted": self._accepted,
            "rejected": self._rejected,
            "total": self._accepted + self._rejected,
        }


_concurrency: Optional[ConcurrencyLimiter] = None
_quotas: Optional[UserQuotaManager] = None
_backpressure: Optional[BackpressureManager] = None


def get_concurrency_limiter() -> ConcurrencyLimiter:
    global _concurrency
    if _concurrency is None:
        _concurrency = ConcurrencyLimiter()
    return _concurrency


def get_quota_manager() -> UserQuotaManager:
    global _quotas
    if _quotas is None:
        _quotas = UserQuotaManager()
    return _quotas


def get_backpressure() -> BackpressureManager:
    global _backpressure
    if _backpressure is None:
        _backpressure = BackpressureManager()
    return _backpressure
