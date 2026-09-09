"""Database-backed distributed locking with expiration and renewal."""
import asyncio
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import and_, delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import get_settings
from backend.app.db.database import AsyncSessionLocal
from backend.app.db.models import DistributedLockDB

logger = logging.getLogger("nova.production.locks")
settings = get_settings()


class DistributedLock:
    """Database-backed distributed lock with owner tracking, expiration, and renewal."""

    def __init__(self, lock_key: str, owner: Optional[str] = None, timeout: Optional[float] = None):
        self.lock_key = lock_key
        self.owner = owner or f"lock-{uuid.uuid4().hex[:8]}"
        self.timeout = timeout or settings.LOCK_DEFAULT_TIMEOUT
        self._acquired = False
        self._renewal_task: Optional[asyncio.Task] = None

    async def acquire(self, wait: bool = True, wait_timeout: Optional[float] = None) -> bool:
        """Acquire the lock. If wait=True, retry until acquired or timeout."""
        wait_timeout = wait_timeout or settings.LOCK_MAX_ACQUIRE_WAIT
        deadline = asyncio.get_event_loop().time() + wait_timeout

        while True:
            acquired = await self._try_acquire()
            if acquired:
                return True
            if not wait:
                return False
            if asyncio.get_event_loop().time() >= deadline:
                return False
            await asyncio.sleep(0.1)

    async def _try_acquire(self) -> bool:
        """Attempt to acquire the lock once."""
        now = datetime.now(tz=timezone.utc)
        expires = now + timedelta(seconds=self.timeout)

        async with AsyncSessionLocal() as session:
            # Try to delete expired locks first
            await session.execute(
                delete(DistributedLockDB).where(DistributedLockDB.expires_at < now)
            )

            # Try to insert new lock
            existing = await session.execute(
                select(DistributedLockDB).where(DistributedLockDB.lock_key == self.lock_key)
            )
            existing_lock = existing.scalar_one_or_none()

            if existing_lock:
                if existing_lock.owner == self.owner:
                    # Reentrant lock - renew
                    await session.execute(
                        update(DistributedLockDB)
                        .where(DistributedLockDB.lock_key == self.lock_key)
                        .values(expires_at=expires, renewal_count=DistributedLockDB.renewal_count + 1)
                    )
                    await session.commit()
                    self._acquired = True
                    return True
                # Lock held by another owner
                await session.commit()
                return False

            # Acquire new lock
            lock = DistributedLockDB(
                lock_key=self.lock_key,
                owner=self.owner,
                acquired_at=now,
                expires_at=expires,
            )
            session.add(lock)
            await session.commit()
            self._acquired = True
            self._start_renewal()
            logger.debug("Lock acquired: %s by %s", self.lock_key, self.owner)
            return True

    async def release(self) -> bool:
        """Release the lock."""
        if self._renewal_task:
            self._renewal_task.cancel()
            try:
                await self._renewal_task
            except asyncio.CancelledError:
                pass

        async with AsyncSessionLocal() as session:
            result = await session.execute(
                delete(DistributedLockDB).where(
                    and_(
                        DistributedLockDB.lock_key == self.lock_key,
                        DistributedLockDB.owner == self.owner,
                    )
                )
            )
            await session.commit()
            self._acquired = result.rowcount > 0
            if self._acquired:
                logger.debug("Lock released: %s by %s", self.lock_key, self.owner)
            return self._acquired

    async def renew(self) -> bool:
        """Renew the lock expiration."""
        if not self._acquired:
            return False
        now = datetime.now(tz=timezone.utc)
        expires = now + timedelta(seconds=self.timeout)
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                update(DistributedLockDB)
                .where(
                    and_(
                        DistributedLockDB.lock_key == self.lock_key,
                        DistributedLockDB.owner == self.owner,
                    )
                )
                .values(expires_at=expires, renewal_count=DistributedLockDB.renewal_count + 1)
            )
            await session.commit()
            return result.rowcount > 0

    def _start_renewal(self) -> None:
        """Start background renewal task."""
        async def _renew_loop():
            while self._acquired:
                try:
                    await asyncio.sleep(settings.LOCK_RENEWAL_INTERVAL)
                    if self._acquired:
                        await self.renew()
                except asyncio.CancelledError:
                    break
                except Exception as e:
                    logger.warning("Lock renewal failed for %s: %s", self.lock_key, e)
                    break

        self._renewal_task = asyncio.create_task(_renew_loop())

    @property
    def is_acquired(self) -> bool:
        return self._acquired

    async def __aenter__(self):
        acquired = await self.acquire()
        if not acquired:
            raise TimeoutError(f"Could not acquire lock: {self.lock_key}")
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.release()


class LockManager:
    """Manages distributed locks for operations."""

    @staticmethod
    async def cleanup_expired_locks() -> int:
        """Remove expired locks."""
        now = datetime.now(tz=timezone.utc)
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                delete(DistributedLockDB).where(DistributedLockDB.expires_at < now)
            )
            await session.commit()
            return result.rowcount

    @staticmethod
    async def get_active_locks():
        """List all active locks."""
        now = datetime.now(tz=timezone.utc)
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(DistributedLockDB).where(DistributedLockDB.expires_at >= now)
            )
            return [
                {
                    "key": lock.lock_key,
                    "owner": lock.owner,
                    "acquired_at": lock.acquired_at.isoformat() if lock.acquired_at else None,
                    "expires_at": lock.expires_at.isoformat() if lock.expires_at else None,
                    "renewals": lock.renewal_count,
                }
                for lock in result.scalars().all()
            ]
