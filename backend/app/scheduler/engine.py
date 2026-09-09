"""Core scheduler engine for AEVRIX Phase 20."""
import asyncio
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import select, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.database import AsyncSessionLocal  # noqa: F401 - used in _get_session fallback
from backend.app.db.models import ScheduledTaskDB, ScheduledTaskExecutionDB
from backend.app.core.config import get_settings
from backend.app.core.logging import logger
from backend.app.scheduler.parser import ScheduleParser
from backend.app.scheduler.executor import ScheduledTaskExecutor

settings = get_settings()

_scheduler_engine: Optional["SchedulerEngine"] = None
_db_session_override: Optional[Any] = None


def set_db_session_override(session) -> None:
    """Override the DB session for testing."""
    global _db_session_override
    _db_session_override = session


def clear_db_session_override() -> None:
    """Clear the DB session override."""
    global _db_session_override
    _db_session_override = None


class SchedulerEngine:
    """Reliable scheduler service for automated task execution."""

    def __init__(self):
        self._poll_task: Optional[asyncio.Task] = None
        self._running_executions: Dict[str, asyncio.Task] = {}
        self._executor = ScheduledTaskExecutor()
        self._event_subscribers: Dict[str, List] = {}
        self._started = False

    def subscribe_events(self, callback) -> None:
        """Subscribe to scheduler events for SSE."""
        if "_global" not in self._event_subscribers:
            self._event_subscribers["_global"] = []
        self._event_subscribers["_global"].append(callback)

    def unsubscribe_events(self, callback) -> None:
        if "_global" in self._event_subscribers:
            try:
                self._event_subscribers["_global"].remove(callback)
            except ValueError:
                pass

    async def _emit_event(self, event_type: str, data: Dict[str, Any]) -> None:
        for cb in self._event_subscribers.get("_global", []):
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(event_type, data)
                else:
                    cb(event_type, data)
            except Exception as e:
                logger.warning("Scheduler event forward error: %s", e)

    def start(self) -> None:
        """Start the scheduler polling loop."""
        if self._started:
            return
        self._started = True
        self._poll_task = asyncio.create_task(self._poll_loop())
        logger.info("Scheduler engine started (poll interval: %ss)", settings.SCHEDULER_POLL_INTERVAL)

    def stop(self) -> None:
        """Stop the scheduler polling loop."""
        if self._poll_task and not self._poll_task.done():
            self._poll_task.cancel()
        self._started = False
        logger.info("Scheduler engine stopped")

    async def _poll_loop(self) -> None:
        """Main scheduler polling loop."""
        while True:
            try:
                await asyncio.sleep(settings.SCHEDULER_POLL_INTERVAL)
                await self._tick()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Scheduler tick error: %s", e)
                await asyncio.sleep(5)

    async def _tick(self) -> None:
        """Single scheduler tick - find and execute due tasks."""
        try:
            async with self._get_session() as db:
                now = datetime.now(tz=timezone.utc)

                # Find due tasks with distributed locking
                query = select(ScheduledTaskDB).where(
                    ScheduledTaskDB.enabled == True,
                    ScheduledTaskDB.status == "active",
                    ScheduledTaskDB.next_run_at.isnot(None),
                    ScheduledTaskDB.next_run_at <= now,
                    or_(
                        ScheduledTaskDB.lock_key.is_(None),
                        ScheduledTaskDB.lock_until < now,
                    ),
                ).order_by(ScheduledTaskDB.next_run_at)

                result = await db.execute(query)
                due_tasks = result.scalars().all()

                for task in due_tasks:
                    # Try to acquire lock
                    locked = await self._acquire_lock(db, task)
                    if not locked:
                        continue

                    # Check execution limits
                    if task.max_runs and task.run_count >= task.max_runs:
                        await self._expire_task(db, task)
                        continue

                    if task.expires_at and task.expires_at <= now:
                        await self._expire_task(db, task)
                        continue

                    # Create execution record and execute
                    asyncio.create_task(self._execute_task(db, task.id))

                await db.commit()

        except Exception as e:
            logger.error("Scheduler tick error: %s", e)

    async def _acquire_lock(self, db: AsyncSession, task: ScheduledTaskDB) -> bool:
        """Acquire a distributed lock on a task."""
        lock_key = str(uuid.uuid4())
        lock_duration = timedelta(seconds=60)

        task.lock_key = lock_key
        task.lock_until = datetime.now(tz=timezone.utc) + lock_duration
        await db.flush()
        return True

    async def _release_lock(self, db: AsyncSession, task_id: str) -> None:
        """Release the lock on a task."""
        task = await db.get(ScheduledTaskDB, task_id)
        if task:
            task.lock_key = None
            task.lock_until = None
            await db.flush()

    async def _expire_task(self, db: AsyncSession, task: ScheduledTaskDB) -> None:
        """Mark a task as expired."""
        task.status = "expired"
        task.enabled = False
        await db.flush()
        await self._emit_event("scheduled_task_expired", {"task_id": task.id})

    async def _execute_task(self, db: AsyncSession, task_id: str) -> None:
        """Execute a single scheduled task."""
        async with self._get_session() as exec_db:
            try:
                task = await exec_db.get(ScheduledTaskDB, task_id)
                if not task or not task.enabled:
                    return

                # Create execution record
                exec_record = ScheduledTaskExecutionDB(
                    id=str(uuid.uuid4()),
                    task_id=task.id,
                    user_id=task.user_id,
                    scheduled_for=task.next_run_at or datetime.now(tz=timezone.utc),
                    started_at=datetime.now(tz=timezone.utc),
                    status="running",
                )
                exec_db.add(exec_record)
                await exec_db.flush()

                # Update task status
                task.status = "running"
                await exec_db.flush()

                await self._emit_event("scheduled_task_started", {
                    "task_id": task.id,
                    "execution_id": exec_record.id,
                })

                # Execute with timeout
                try:
                    result = await asyncio.wait_for(
                        self._executor.execute_task(
                            task_id=task.id,
                            task_record=task,
                            user_id=task.user_id,
                            db=exec_db,
                        ),
                        timeout=task.timeout_seconds,
                    )
                except asyncio.TimeoutError:
                    result = {
                        "status": "timed_out",
                        "error": f"Execution timed out after {task.timeout_seconds}s",
                        "duration_ms": task.timeout_seconds * 1000,
                    }

                # Update execution record
                exec_record.completed_at = datetime.now(tz=timezone.utc)
                exec_record.status = result.get("status", "failed")
                exec_record.duration_ms = result.get("duration_ms", 0)
                exec_record.result_summary = json.dumps(result.get("result", {}))[:5000] if result.get("result") else None
                exec_record.error_message = result.get("error", "")[:2000] if result.get("error") else None

                # Update task
                task.last_run_at = datetime.now(tz=timezone.utc)
                task.last_run_status = result.get("status", "failed")
                task.run_count += 1
                task.status = "active"

                if result.get("status") == "failed":
                    task.retry_count += 1
                    if task.retry_count >= task.max_retries:
                        task.status = "failed"
                        task.enabled = False
                        await self._emit_event("scheduled_task_failed", {
                            "task_id": task.id,
                            "error": result.get("error", "Max retries exceeded"),
                        })
                else:
                    task.retry_count = 0
                    await self._emit_event("scheduled_task_completed", {
                        "task_id": task.id,
                        "execution_id": exec_record.id,
                    })

                # Calculate next run
                if task.task_type != "one_time" or result.get("status") != "completed":
                    next_run = ScheduleParser.compute_next_run(
                        json.loads(task.schedule_json),
                        task.timezone,
                    )
                    task.next_run_at = next_run
                else:
                    task.next_run_at = None
                    task.status = "completed"
                    task.enabled = False

                await exec_db.commit()

            except Exception as e:
                logger.error("Task execution error: %s", e)
                try:
                    task = await exec_db.get(ScheduledTaskDB, task_id)
                    if task:
                        task.status = "active"
                        task.lock_key = None
                        task.lock_until = None
                        await exec_db.commit()
                except Exception:
                    pass

    def _get_session(self):
        """Get a database session, using override if available."""
        if _db_session_override is not None:
            from contextlib import asynccontextmanager

            @asynccontextmanager
            async def _override():
                yield _db_session_override

            return _override()
        from contextlib import asynccontextmanager

        @asynccontextmanager
        async def _new_session():
            async with AsyncSessionLocal() as session:
                yield session

        return _new_session()

    # ─── CRUD Operations ─────────────────────────────────────────────────

    async def create_task(
        self,
        user_id: str,
        name: str,
        prompt: str,
        schedule_config: Dict[str, Any],
        timezone_str: str = "UTC",
        description: str = "",
        workflow_id: Optional[str] = None,
        skill_id: Optional[str] = None,
        agent_type: Optional[str] = None,
        max_runs: Optional[int] = None,
        max_retries: int = 3,
        timeout_seconds: float = 300.0,
        expires_at: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Create a new scheduled task."""
        # Validate schedule
        valid, msg = ScheduleParser.validate_schedule(schedule_config)
        if not valid:
            raise ValueError(f"Invalid schedule: {msg}")

        # Check resource limits
        async with self._get_session() as db:
            count_result = await db.execute(
                select(func.count(ScheduledTaskDB.id)).where(
                    ScheduledTaskDB.user_id == user_id,
                    ScheduledTaskDB.status.in_(["active", "paused"]),
                )
            )
            active_count = count_result.scalar()
            if active_count >= settings.MAX_SCHEDULED_TASKS_PER_USER:
                raise ValueError(f"Maximum scheduled tasks ({settings.MAX_SCHEDULED_TASKS_PER_USER}) reached")

            # Compute next run
            next_run = ScheduleParser.compute_next_run(schedule_config, timezone_str)

            task = ScheduledTaskDB(
                id=str(uuid.uuid4()),
                user_id=user_id,
                name=name,
                description=description,
                task_type=schedule_config.get("type", "one_time"),
                schedule_json=json.dumps(schedule_config),
                timezone=timezone_str,
                prompt=prompt,
                workflow_id=workflow_id,
                skill_id=skill_id,
                agent_type=agent_type,
                status="active",
                enabled=True,
                next_run_at=next_run,
                max_runs=max_runs,
                max_retries=max_retries,
                timeout_seconds=timeout_seconds,
                expires_at=expires_at,
            )
            db.add(task)
            await db.commit()
            await db.refresh(task)

            await self._emit_event("scheduled_task_created", {"task_id": task.id})

            return self._task_to_dict(task)

    async def get_task(self, task_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Get a scheduled task by ID with ownership check."""
        async with self._get_session() as db:
            task = await db.get(ScheduledTaskDB, task_id)
            if not task or task.user_id != user_id:
                return None
            return self._task_to_dict(task)

    async def list_tasks(
        self,
        user_id: str,
        status: Optional[str] = None,
        enabled: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """List scheduled tasks for a user."""
        async with self._get_session() as db:
            conditions = [ScheduledTaskDB.user_id == user_id]
            if status:
                conditions.append(ScheduledTaskDB.status == status)
            if enabled is not None:
                conditions.append(ScheduledTaskDB.enabled == enabled)

            count_result = await db.execute(
                select(func.count(ScheduledTaskDB.id)).where(and_(*conditions))
            )
            total = count_result.scalar()

            result = await db.execute(
                select(ScheduledTaskDB)
                .where(and_(*conditions))
                .order_by(ScheduledTaskDB.created_at.desc())
                .offset(offset)
                .limit(limit)
            )
            tasks = [self._task_to_dict(t) for t in result.scalars().all()]
            return tasks, total

    async def update_task(
        self,
        task_id: str,
        user_id: str,
        **updates,
    ) -> Optional[Dict[str, Any]]:
        """Update a scheduled task."""
        async with self._get_session() as db:
            task = await db.get(ScheduledTaskDB, task_id)
            if not task or task.user_id != user_id:
                return None

            for key, value in updates.items():
                if value is not None and hasattr(task, key):
                    setattr(task, key, value)

            # Recompute next_run if schedule changed
            if "schedule_json" in updates or "timezone" in updates:
                sched = json.loads(task.schedule_json)
                task.next_run_at = ScheduleParser.compute_next_run(sched, task.timezone)

            await db.commit()
            await db.refresh(task)
            await self._emit_event("scheduled_task_updated", {"task_id": task.id})
            return self._task_to_dict(task)

    async def pause_task(self, task_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Pause a scheduled task."""
        async with self._get_session() as db:
            task = await db.get(ScheduledTaskDB, task_id)
            if not task or task.user_id != user_id:
                return None
            task.status = "paused"
            task.enabled = False
            await db.commit()
            await db.refresh(task)
            await self._emit_event("scheduled_task_paused", {"task_id": task.id})
            return self._task_to_dict(task)

    async def resume_task(self, task_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Resume a paused scheduled task."""
        async with self._get_session() as db:
            task = await db.get(ScheduledTaskDB, task_id)
            if not task or task.user_id != user_id:
                return None
            task.status = "active"
            task.enabled = True
            # Recompute next run
            sched = json.loads(task.schedule_json)
            task.next_run_at = ScheduleParser.compute_next_run(sched, task.timezone)
            await db.commit()
            await db.refresh(task)
            await self._emit_event("scheduled_task_resumed", {"task_id": task.id})
            return self._task_to_dict(task)

    async def cancel_task(self, task_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Cancel a scheduled task."""
        async with self._get_session() as db:
            task = await db.get(ScheduledTaskDB, task_id)
            if not task or task.user_id != user_id:
                return None
            task.status = "cancelled"
            task.enabled = False
            task.next_run_at = None
            await db.commit()
            await db.refresh(task)
            await self._emit_event("scheduled_task_cancelled", {"task_id": task.id})
            return self._task_to_dict(task)

    async def delete_task(self, task_id: str, user_id: str) -> bool:
        """Delete a scheduled task."""
        async with self._get_session() as db:
            task = await db.get(ScheduledTaskDB, task_id)
            if not task or task.user_id != user_id:
                return False
            await db.delete(task)
            await db.commit()
            return True

    async def run_now(self, task_id: str, user_id: str) -> Optional[Dict[str, Any]]:
        """Manually trigger a scheduled task."""
        async with self._get_session() as db:
            task = await db.get(ScheduledTaskDB, task_id)
            if not task or task.user_id != user_id:
                return None
            if task.status == "running":
                return None

            # Execute immediately
            asyncio.create_task(self._execute_task(db, task.id))
            return {"status": "triggered", "task_id": task.id}

    async def get_executions(
        self,
        task_id: str,
        user_id: str,
        limit: int = 20,
        offset: int = 0,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """Get execution history for a task."""
        async with self._get_session() as db:
            task = await db.get(ScheduledTaskDB, task_id)
            if not task or task.user_id != user_id:
                return [], 0

            count_result = await db.execute(
                select(func.count(ScheduledTaskExecutionDB.id)).where(
                    ScheduledTaskExecutionDB.task_id == task_id
                )
            )
            total = count_result.scalar()

            result = await db.execute(
                select(ScheduledTaskExecutionDB)
                .where(ScheduledTaskExecutionDB.task_id == task_id)
                .order_by(ScheduledTaskExecutionDB.scheduled_for.desc())
                .offset(offset)
                .limit(limit)
            )
            executions = [self._execution_to_dict(e) for e in result.scalars().all()]
            return executions, total

    async def get_health(self) -> Dict[str, Any]:
        """Get scheduler health status."""
        try:
            async with self._get_session() as db:
                active_count = await db.execute(
                    select(func.count(ScheduledTaskDB.id)).where(
                        ScheduledTaskDB.enabled == True,
                        ScheduledTaskDB.status == "active",
                    )
                )
                running_count = await db.execute(
                    select(func.count(ScheduledTaskDB.id)).where(
                        ScheduledTaskDB.status == "running",
                    )
                )
                return {
                    "scheduler": "healthy" if self._started else "stopped",
                    "worker": "healthy",
                    "database": "healthy",
                    "active_tasks": active_count.scalar(),
                    "running_tasks": running_count.scalar(),
                    "poll_interval": settings.SCHEDULER_POLL_INTERVAL,
                }
        except Exception as e:
            return {"scheduler": "unhealthy", "error": str(e)}

    # ─── Helpers ─────────────────────────────────────────────────────────

    def _task_to_dict(self, task: ScheduledTaskDB) -> Dict[str, Any]:
        return {
            "id": task.id,
            "user_id": task.user_id,
            "name": task.name,
            "description": task.description or "",
            "task_type": task.task_type,
            "schedule": json.loads(task.schedule_json) if task.schedule_json else {},
            "timezone": task.timezone,
            "prompt": task.prompt,
            "workflow_id": task.workflow_id,
            "skill_id": task.skill_id,
            "agent_type": task.agent_type,
            "status": task.status,
            "enabled": task.enabled,
            "next_run_at": task.next_run_at.isoformat() if task.next_run_at else None,
            "last_run_at": task.last_run_at.isoformat() if task.last_run_at else None,
            "last_run_status": task.last_run_status,
            "run_count": task.run_count,
            "max_runs": task.max_runs,
            "max_retries": task.max_retries,
            "timeout_seconds": task.timeout_seconds,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
            "expires_at": task.expires_at.isoformat() if task.expires_at else None,
        }

    def _execution_to_dict(self, exec: ScheduledTaskExecutionDB) -> Dict[str, Any]:
        return {
            "id": exec.id,
            "task_id": exec.task_id,
            "scheduled_for": exec.scheduled_for.isoformat() if exec.scheduled_for else None,
            "started_at": exec.started_at.isoformat() if exec.started_at else None,
            "completed_at": exec.completed_at.isoformat() if exec.completed_at else None,
            "status": exec.status,
            "result_summary": exec.result_summary,
            "error_message": exec.error_message,
            "duration_ms": exec.duration_ms,
        }


def get_scheduler_engine() -> SchedulerEngine:
    """Get or create the singleton scheduler engine."""
    global _scheduler_engine
    if _scheduler_engine is None:
        _scheduler_engine = SchedulerEngine()
    return _scheduler_engine
