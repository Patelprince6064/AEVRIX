"""Crash recovery and heartbeat system for missions."""
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import get_settings
from backend.app.db.models import MissionDB, MissionExecutionDB, MissionTaskDB
from backend.app.mission.models import MissionStatus, TaskStatus

logger = logging.getLogger("nova.mission.recovery")
settings = get_settings()


class RecoveryManager:
    """Handles crash recovery, heartbeat monitoring, and stuck task detection."""

    async def recover_incomplete_missions(self, db: AsyncSession) -> List[str]:
        query = select(MissionDB).where(
            MissionDB.status.in_([
                MissionStatus.RUNNING.value,
                MissionStatus.WAITING.value,
                MissionStatus.REPLANNING.value,
            ])
        )
        result = await db.execute(query)
        missions = result.scalars().all()
        recovered = []

        for mission in missions:
            if await self._recover_mission(db, mission):
                recovered.append(mission.id)

        if recovered:
            await db.commit()
            logger.info("Recovered %d missions after restart", len(recovered))

        return recovered

    async def _recover_mission(self, db: AsyncSession, mission: MissionDB) -> bool:
        now = datetime.now(tz=timezone.utc)

        if mission.lease_until and mission.lease_until < now:
            logger.warning("Mission %s lease expired, recovering", mission.id)
            mission.worker_id = None
            mission.lease_until = None

        if mission.status == MissionStatus.RUNNING.value:
            running_tasks = await self._get_running_tasks(db, mission.id)
            for task in running_tasks:
                stale_threshold = now - timedelta(seconds=settings.MISSION_HEARTBEAT_TIMEOUT)
                if task.started_at and task.started_at < stale_threshold:
                    logger.warning("Task %s is stale, marking for retry", task.id)
                    task.status = TaskStatus.READY.value
                    task.error = "Stale execution detected after restart"
                    task.started_at = None

        return True

    async def _get_running_tasks(self, db: AsyncSession, mission_id: str) -> List[MissionTaskDB]:
        query = select(MissionTaskDB).where(
            and_(
                MissionTaskDB.mission_id == mission_id,
                MissionTaskDB.status == TaskStatus.RUNNING.value,
            )
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    async def check_stale_workers(self, db: AsyncSession) -> List[str]:
        now = datetime.now(tz=timezone.utc)
        stale_threshold = now - timedelta(seconds=settings.MISSION_HEARTBEAT_TIMEOUT)

        query = select(MissionDB).where(
            and_(
                MissionDB.status == MissionStatus.RUNNING.value,
                MissionDB.worker_id.isnot(None),
                MissionDB.last_heartbeat < stale_threshold,
            )
        )
        result = await db.execute(query)
        stale_missions = result.scalars().all()
        recovered = []

        for mission in stale_missions:
            logger.warning("Stale worker detected for mission %s", mission.id)
            mission.worker_id = None
            mission.lease_until = None
            mission.status = MissionStatus.RUNNING.value
            recovered.append(mission.id)

        if recovered:
            await db.commit()

        return recovered

    async def update_heartbeat(self, db: AsyncSession, mission_id: str, worker_id: str) -> bool:
        query = select(MissionDB).where(MissionDB.id == mission_id)
        result = await db.execute(query)
        mission = result.scalar_one_or_none()
        if not mission:
            return False

        now = datetime.now(tz=timezone.utc)
        mission.last_heartbeat = now
        mission.worker_id = worker_id
        mission.lease_until = now + timedelta(seconds=settings.MISSION_HEARTBEAT_TIMEOUT)
        await db.flush()
        return True

    async def acquire_lease(self, db: AsyncSession, mission_id: str, worker_id: str) -> bool:
        query = select(MissionDB).where(MissionDB.id == mission_id)
        result = await db.execute(query)
        mission = result.scalar_one_or_none()
        if not mission:
            return False

        now = datetime.now(tz=timezone.utc)
        if mission.lease_until and mission.lease_until > now and mission.worker_id != worker_id:
            logger.warning("Mission %s is leased to %s", mission.id, mission.worker_id)
            return False

        mission.worker_id = worker_id
        mission.last_heartbeat = now
        mission.lease_until = now + timedelta(seconds=settings.MISSION_HEARTBEAT_TIMEOUT)
        await db.flush()
        return True

    async def check_timeouts(self, db: AsyncSession) -> List[str]:
        now = datetime.now(tz=timezone.utc)
        timed_out = []

        query = select(MissionDB).where(
            and_(
                MissionDB.status.in_([
                    MissionStatus.RUNNING.value,
                    MissionStatus.WAITING.value,
                ]),
            )
        )
        result = await db.execute(query)
        missions = result.scalars().all()

        for mission in missions:
            if mission.started_at:
                elapsed = (now - mission.started_at).total_seconds()
                if elapsed > mission.max_runtime:
                    mission.status = MissionStatus.TIMED_OUT.value
                    mission.failed_at = now
                    mission.error = f"Mission timed out after {elapsed:.0f}s (limit: {mission.max_runtime}s)"
                    timed_out.append(mission.id)
                    logger.warning("Mission %s timed out", mission.id)

            if mission.deadline and now > mission.deadline:
                mission.status = MissionStatus.EXPIRED.value
                mission.failed_at = now
                mission.error = "Mission deadline exceeded"
                timed_out.append(mission.id)
                logger.warning("Mission %s expired (deadline)", mission.id)

        if timed_out:
            await db.commit()

        return timed_out
