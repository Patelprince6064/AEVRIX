"""Core mission service - the autonomous agent engine for Phase 21."""
import asyncio
import json
import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, AsyncIterator, Dict, List, Optional

from sqlalchemy import and_, select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.config import get_settings
from backend.app.db.database import AsyncSessionLocal
from backend.app.db.models import MissionDB, MissionTaskDB, MissionExecutionDB, MissionEventDB
from backend.app.mission.checkpoint import CheckpointManager
from backend.app.mission.events import get_mission_event_bus
from backend.app.mission.executor import TaskExecutor
from backend.app.mission.models import (
    MissionEvent,
    MissionPlan,
    MissionPriority,
    MissionStatus,
    TaskStatus,
    VerificationStatus,
    MISSION_TRANSITIONS,
    TASK_TRANSITIONS,
)
from backend.app.mission.planner import MissionPlanner
from backend.app.mission.recovery import RecoveryManager

logger = get_settings()
logger = logging.getLogger("nova.mission.service")
settings = get_settings()

_mission_service: Optional["MissionService"] = None


class MissionService:
    """Core engine for long-running autonomous missions."""

    def __init__(self):
        self._planner = MissionPlanner()
        self._executor = TaskExecutor()
        self._checkpoint_mgr = CheckpointManager()
        self._recovery_mgr = RecoveryManager()
        self._event_bus = get_mission_event_bus()
        self._running_missions: Dict[str, asyncio.Task] = {}
        self._started = False

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        asyncio.create_task(self._recovery_loop())
        asyncio.create_task(self._timeout_loop())
        asyncio.create_task(self._heartbeat_loop())
        logger.info("Mission engine started")

    def stop(self) -> None:
        for task in self._running_missions.values():
            if not task.done():
                task.cancel()
        self._started = False
        logger.info("Mission engine stopped")

    async def _recovery_loop(self) -> None:
        while self._started:
            try:
                await asyncio.sleep(60)
                async with AsyncSessionLocal() as db:
                    await self._recovery_mgr.recover_incomplete_missions(db)
                    await self._recovery_mgr.check_stale_workers(db)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Recovery loop error: %s", e)
                await asyncio.sleep(10)

    async def _timeout_loop(self) -> None:
        while self._started:
            try:
                await asyncio.sleep(30)
                async with AsyncSessionLocal() as db:
                    timed_out = await self._recovery_mgr.check_timeouts(db)
                    for mission_id in timed_out:
                        await self._event_bus.emit("mission_timed_out", {"mission_id": mission_id}, mission_id)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Timeout loop error: %s", e)
                await asyncio.sleep(10)

    async def _heartbeat_loop(self) -> None:
        while self._started:
            try:
                await asyncio.sleep(15)
                async with AsyncSessionLocal() as db:
                    for mission_id in list(self._running_missions.keys()):
                        worker_id = f"worker-{uuid.uuid4().hex[:8]}"
                        await self._recovery_mgr.update_heartbeat(db, mission_id, worker_id)
                    await db.commit()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Heartbeat loop error: %s", e)

    def _validate_transition(self, current: str, target: str, transitions: dict) -> bool:
        try:
            current_enum = type(list(transitions.keys())[0])(current)
            target_enum = type(list(transitions.keys())[0])(target)
            return target_enum in transitions.get(current_enum, [])
        except (ValueError, KeyError):
            return False

    async def create_mission(
        self,
        db: AsyncSession,
        user_id: str,
        objective: str,
        title: str = "",
        description: str = "",
        priority: str = "normal",
        deadline: Optional[datetime] = None,
        max_runtime: Optional[float] = None,
        max_steps: Optional[int] = None,
        max_tool_calls: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> MissionDB:
        active_count = await self._count_active_missions(db, user_id)
        if active_count >= settings.MAX_ACTIVE_MISSIONS_PER_USER:
            raise ValueError(f"Maximum active missions ({settings.MAX_ACTIVE_MISSIONS_PER_USER}) reached")

        total_active = await self._count_total_active_missions(db)
        if total_active >= settings.MAX_GLOBAL_ACTIVE_MISSIONS:
            raise ValueError("Maximum global active missions reached")

        mission = MissionDB(
            user_id=user_id,
            title=title or objective[:200],
            objective=objective,
            description=description,
            status=MissionStatus.DRAFT.value,
            priority=priority,
            deadline=deadline,
            max_runtime=max_runtime or settings.MISSION_MAX_RUNTIME,
            max_steps=max_steps or settings.MISSION_MAX_STEPS,
            max_tool_calls=max_tool_calls or settings.MISSION_MAX_TOOL_CALLS,
            metadata_json=json.dumps(metadata or {}),
        )
        db.add(mission)
        await db.flush()

        await self._emit_event(db, mission.id, "mission_created", {
            "mission_id": mission.id,
            "objective": objective,
            "title": mission.title,
        })

        return mission

    async def plan_mission(self, db: AsyncSession, mission_id: str, user_id: str) -> MissionDB:
        mission = await self._get_user_mission(db, mission_id, user_id)
        if not mission:
            raise ValueError("Mission not found")

        if not self._validate_transition(mission.status, MissionStatus.PLANNING.value, MISSION_TRANSITIONS):
            raise ValueError(f"Cannot plan mission in status '{mission.status}'")

        mission.status = MissionStatus.PLANNING.value
        await db.flush()

        await self._emit_event(db, mission.id, "mission_planning", {"mission_id": mission.id})

        plan = await self._planner.create_plan(
            objective=mission.objective,
            description=mission.description or "",
        )

        mission.plan_json = json.dumps(plan.to_dict())
        mission.total_steps = len(plan.tasks)
        mission.current_step = 0
        mission.status = MissionStatus.READY.value

        for task_data in plan.tasks:
            task = MissionTaskDB(
                mission_id=mission.id,
                step_number=task_data.get("step_number", 0),
                title=task_data.get("title", ""),
                description=task_data.get("description", ""),
                status=TaskStatus.PENDING.value,
                assigned_agent=task_data.get("assigned_agent"),
                assigned_skill=task_data.get("assigned_skill"),
                required_tools_json=json.dumps(task_data.get("required_tools", [])),
                dependencies_json=json.dumps(task_data.get("dependencies", [])),
                verification_status=VerificationStatus.PENDING.value,
                max_retries=settings.MISSION_MAX_RETRIES,
                metadata_json=json.dumps(task_data.get("metadata", {})),
            )
            db.add(task)

        await db.flush()

        await self._emit_event(db, mission.id, "mission_ready", {
            "mission_id": mission.id,
            "total_steps": mission.total_steps,
            "plan_version": mission.plan_version,
        })

        return mission

    async def run_mission(self, db: AsyncSession, mission_id: str, user_id: str) -> MissionDB:
        mission = await self._get_user_mission(db, mission_id, user_id)
        if not mission:
            raise ValueError("Mission not found")

        if mission.status == MissionStatus.DRAFT.value:
            mission = await self.plan_mission(db, mission_id, user_id)

        if not self._validate_transition(mission.status, MissionStatus.RUNNING.value, MISSION_TRANSITIONS):
            raise ValueError(f"Cannot run mission in status '{mission.status}'")

        worker_id = f"worker-{uuid.uuid4().hex[:8]}"
        if not await self._recovery_mgr.acquire_lease(db, mission.id, worker_id):
            raise ValueError("Cannot acquire mission lease")

        mission.status = MissionStatus.RUNNING.value
        mission.started_at = mission.started_at or datetime.now(tz=timezone.utc)
        mission.last_heartbeat = datetime.now(tz=timezone.utc)
        await db.commit()

        await self._emit_event(db, mission.id, "mission_started", {"mission_id": mission.id})

        exec_task = asyncio.create_task(self._execute_mission_loop(mission.id, user_id))
        self._running_missions[mission.id] = exec_task

        return mission

    async def _execute_mission_loop(self, mission_id: str, user_id: str) -> None:
        worker_id = f"worker-{uuid.uuid4().hex[:8]}"
        try:
            while True:
                async with AsyncSessionLocal() as db:
                    mission = await self._load_mission(db, mission_id)
                    if not mission or mission.status not in (
                        MissionStatus.RUNNING.value,
                        MissionStatus.REPLANNING.value,
                    ):
                        break

                    if await self._check_limits(db, mission):
                        break

                    await self._recovery_mgr.update_heartbeat(db, mission.id, worker_id)
                    await db.commit()

                async with AsyncSessionLocal() as db:
                    mission = await self._load_mission(db, mission_id)
                    tasks = await self._get_mission_tasks(db, mission_id)

                    ready_tasks = self._get_ready_tasks(tasks)
                    if not ready_tasks:
                        all_done = all(
                            t.status in (TaskStatus.COMPLETED.value, TaskStatus.SKIPPED.value, TaskStatus.CANCELLED.value)
                            for t in tasks
                        )
                        if all_done:
                            await self._finalize_mission(db, mission)
                            await db.commit()
                            break
                        waiting_tasks = [t for t in tasks if t.status in (TaskStatus.WAITING.value, TaskStatus.BLOCKED.value)]
                        if waiting_tasks:
                            mission.status = MissionStatus.WAITING.value
                            await db.commit()
                            await asyncio.sleep(2)
                            continue
                        has_failed = any(t.status == TaskStatus.FAILED.value for t in tasks)
                        if has_failed and settings.MISSION_REPLANNING_ENABLED:
                            await self._handle_replanning(db, mission, tasks)
                            await db.commit()
                            continue
                        break

                    task = ready_tasks[0]
                    task.status = TaskStatus.RUNNING.value
                    task.started_at = datetime.now(tz=timezone.utc)
                    await db.commit()

                    await self._emit_event(db, mission_id, "mission_task_started", {
                        "mission_id": mission_id,
                        "task_id": task.id,
                        "task_title": task.title,
                        "step": task.step_number,
                    })

                    execution = MissionExecutionDB(
                        mission_id=mission_id,
                        task_id=task.id,
                        attempt_number=task.retry_count + 1,
                        worker_id=worker_id,
                        status="running",
                        started_at=datetime.now(tz=timezone.utc),
                    )
                    db.add(execution)
                    await db.flush()

                    task_dict = {
                        "id": task.id,
                        "title": task.title,
                        "description": task.description,
                        "assigned_agent": task.assigned_agent,
                        "required_tools": json.loads(task.required_tools_json or "[]"),
                        "verification": json.loads(task.metadata_json or "{}").get("verification", {}),
                    }
                    context = {
                        "mission_id": mission_id,
                        "objective": mission.objective,
                        "user_id": user_id,
                    }

                    result = await self._executor.execute_task(task_dict, context)

                    execution.status = result["status"]
                    execution.output_json = json.dumps(result.get("result", {}))
                    execution.error = result.get("error")
                    execution.tool_calls_used = result.get("tool_calls_used", 0)
                    execution.model_calls_used = result.get("model_calls_used", 0)
                    execution.duration_ms = result.get("duration_ms")
                    execution.completed_at = datetime.now(tz=timezone.utc)

                    task.status = result["status"]
                    task.completed_at = datetime.now(tz=timezone.utc) if result["status"] == "completed" else None
                    task.result_json = json.dumps(result.get("result", {}))
                    task.verification_status = result.get("verification", {}).get("passed", False) and VerificationStatus.PASSED.value or VerificationStatus.FAILED.value
                    task.error = result.get("error")
                    task.retry_count += 1

                    mission.total_tool_calls += result.get("tool_calls_used", 0)
                    mission.total_model_calls += result.get("model_calls_used", 0)
                    mission.current_step = sum(
                        1 for t in await self._get_mission_tasks(db, mission_id)
                        if t.status == TaskStatus.COMPLETED.value
                    )
                    mission.progress = mission.current_step / max(mission.total_steps, 1)

                    await db.commit()

                    event_type = "mission_task_completed" if result["status"] == "completed" else "mission_task_failed"
                    await self._emit_event(db, mission_id, event_type, {
                        "mission_id": mission_id,
                        "task_id": task.id,
                        "task_title": task.title,
                        "status": result["status"],
                        "progress": mission.progress,
                    })

                    if result["status"] == "failed":
                        if task.retry_count < task.max_retries:
                            task.status = TaskStatus.READY.value
                            task.error = None
                            await db.commit()
                            await asyncio.sleep(0.5)
                            continue
                        elif settings.MISSION_REPLANNING_ENABLED:
                            await self._handle_replanning(db, mission, await self._get_mission_tasks(db, mission_id))
                            await db.commit()
                    elif result["status"] == "completed":
                        task.error = None
                        await db.commit()

                    await asyncio.sleep(0.5)

        except asyncio.CancelledError:
            logger.info("Mission %s execution cancelled", mission_id)
        except Exception as e:
            logger.error("Mission %s execution error: %s", mission_id, e)
            async with AsyncSessionLocal() as db:
                mission = await self._load_mission(db, mission_id)
                if mission:
                    mission.status = MissionStatus.FAILED.value
                    mission.failed_at = datetime.now(tz=timezone.utc)
                    mission.error = str(e)
                    await db.commit()
                await self._emit_event(db, mission_id, "mission_failed", {
                    "mission_id": mission_id, "error": str(e)
                })
        finally:
            self._running_missions.pop(mission_id, None)

    def _get_ready_tasks(self, tasks: List[MissionTaskDB]) -> List[MissionTaskDB]:
        completed_ids = {t.id for t in tasks if t.status == TaskStatus.COMPLETED.value}
        ready = []
        for task in tasks:
            if task.status not in (TaskStatus.PENDING.value, TaskStatus.READY.value):
                continue
            deps = json.loads(task.dependencies_json or "[]")
            if all(dep in completed_ids for dep in deps):
                ready.append(task)
        return sorted(ready, key=lambda t: t.step_number)

    async def _check_limits(self, db: AsyncSession, mission: MissionDB) -> bool:
        now = datetime.now(tz=timezone.utc)
        if mission.started_at:
            elapsed = (now - mission.started_at).total_seconds()
            if elapsed > mission.max_runtime:
                mission.status = MissionStatus.TIMED_OUT.value
                mission.failed_at = now
                mission.error = f"Max runtime exceeded ({mission.max_runtime}s)"
                await db.commit()
                await self._emit_event(db, mission.id, "mission_timed_out", {"mission_id": mission.id})
                return True

        if mission.total_tool_calls >= mission.max_tool_calls:
            mission.status = MissionStatus.TIMED_OUT.value
            mission.failed_at = now
            mission.error = f"Max tool calls exceeded ({mission.max_tool_calls})"
            await db.commit()
            return True

        if mission.total_model_calls >= mission.max_model_calls:
            mission.status = MissionStatus.TIMED_OUT.value
            mission.failed_at = now
            mission.error = f"Max model calls exceeded ({mission.max_model_calls})"
            await db.commit()
            return True

        return False

    async def _finalize_mission(self, db: AsyncSession, mission: MissionDB) -> None:
        tasks = await self._get_mission_tasks(db, mission.id)
        all_completed = all(
            t.status in (TaskStatus.COMPLETED.value, TaskStatus.SKIPPED.value)
            for t in tasks
        )

        if all_completed:
            mission.status = MissionStatus.COMPLETED.value
            mission.completed_at = datetime.now(tz=timezone.utc)
            mission.progress = 1.0

            await self._checkpoint_mgr.save_checkpoint(db, mission, tasks)

            summary = {
                "total_tasks": len(tasks),
                "completed": sum(1 for t in tasks if t.status == TaskStatus.COMPLETED.value),
                "failed": sum(1 for t in tasks if t.status == TaskStatus.FAILED.value),
                "total_tool_calls": mission.total_tool_calls,
                "total_model_calls": mission.total_model_calls,
            }
            mission.summary_json = json.dumps(summary)

            await self._emit_event(db, mission.id, "mission_completed", {
                "mission_id": mission.id,
                "summary": summary,
            })
        else:
            mission.status = MissionStatus.FAILED.value
            mission.failed_at = datetime.now(tz=timezone.utc)
            failed_tasks = [t for t in tasks if t.status == TaskStatus.FAILED.value]
            mission.error = f"{len(failed_tasks)} tasks failed"

            await self._emit_event(db, mission.id, "mission_failed", {
                "mission_id": mission.id,
                "error": mission.error,
            })

    async def _handle_replanning(self, db: AsyncSession, mission: MissionDB, tasks: List[MissionTaskDB]) -> None:
        if mission.replan_count >= settings.MISSION_MAX_REPLANS:
            mission.status = MissionStatus.FAILED.value
            mission.failed_at = datetime.now(tz=timezone.utc)
            mission.error = f"Max replans exceeded ({settings.MISSION_MAX_REPLANS})"
            return

        mission.status = MissionStatus.REPLANNING.value
        mission.replan_count += 1
        await db.flush()

        await self._emit_event(db, mission.id, "mission_replanning", {
            "mission_id": mission.id,
            "replan_number": mission.replan_count,
        })

        failed_task = None
        for t in tasks:
            if t.status == TaskStatus.FAILED.value:
                failed_task = {
                    "id": t.id,
                    "title": t.title,
                    "description": t.description,
                    "assigned_agent": t.assigned_agent,
                }
                break

        completed_tasks = [
            {"id": t.id, "title": t.title}
            for t in tasks if t.status == TaskStatus.COMPLETED.value
        ]

        new_plan = await self._planner.replan(
            mission_id=mission.id,
            objective=mission.objective,
            completed_tasks=completed_tasks,
            failed_task=failed_task,
            plan_version=mission.plan_version,
        )

        mission.plan_json = json.dumps(new_plan.to_dict())
        mission.plan_version = new_plan.version

        for task_data in new_plan.tasks:
            task = MissionTaskDB(
                mission_id=mission.id,
                step_number=task_data.get("step_number", 0),
                title=task_data.get("title", ""),
                description=task_data.get("description", ""),
                status=TaskStatus.PENDING.value,
                assigned_agent=task_data.get("assigned_agent"),
                dependencies_json=json.dumps(task_data.get("dependencies", [])),
                verification_status=VerificationStatus.PENDING.value,
                max_retries=settings.MISSION_MAX_RETRIES,
            )
            db.add(task)

        mission.total_steps = len(tasks) + len(new_plan.tasks)
        mission.status = MissionStatus.RUNNING.value

    async def _emit_event(self, db: AsyncSession, mission_id: str, event_type: str, data: Dict[str, Any]) -> None:
        event = MissionEventDB(
            mission_id=mission_id,
            event_type=event_type,
            data_json=json.dumps(data),
        )
        db.add(event)
        await self._event_bus.emit(event_type, data, mission_id)

    async def _count_active_missions(self, db: AsyncSession, user_id: str) -> int:
        query = select(func.count()).where(
            and_(
                MissionDB.user_id == user_id,
                MissionDB.status.in_([
                    MissionStatus.RUNNING.value,
                    MissionStatus.WAITING.value,
                    MissionStatus.PLANNING.value,
                    MissionStatus.READY.value,
                    MissionStatus.REPLANNING.value,
                ]),
            )
        )
        result = await db.execute(query)
        return result.scalar() or 0

    async def _count_total_active_missions(self, db: AsyncSession) -> int:
        query = select(func.count()).where(
            MissionDB.status.in_([
                MissionStatus.RUNNING.value,
                MissionStatus.WAITING.value,
                MissionStatus.PLANNING.value,
                MissionStatus.READY.value,
                MissionStatus.REPLANNING.value,
            ])
        )
        result = await db.execute(query)
        return result.scalar() or 0

    async def _get_user_mission(self, db: AsyncSession, mission_id: str, user_id: str) -> Optional[MissionDB]:
        query = select(MissionDB).where(
            and_(MissionDB.id == mission_id, MissionDB.user_id == user_id)
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def _load_mission(self, db: AsyncSession, mission_id: str) -> Optional[MissionDB]:
        query = select(MissionDB).where(MissionDB.id == mission_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def _get_mission_tasks(self, db: AsyncSession, mission_id: str) -> List[MissionTaskDB]:
        query = (
            select(MissionTaskDB)
            .where(MissionTaskDB.mission_id == mission_id)
            .order_by(MissionTaskDB.step_number)
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_mission(self, db: AsyncSession, mission_id: str, user_id: str) -> Optional[MissionDB]:
        return await self._get_user_mission(db, mission_id, user_id)

    async def list_missions(
        self,
        db: AsyncSession,
        user_id: str,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[List[MissionDB], int]:
        conditions = [MissionDB.user_id == user_id]
        if status:
            conditions.append(MissionDB.status == status)

        count_query = select(func.count()).where(and_(*conditions))
        total = (await db.execute(count_query)).scalar() or 0

        query = (
            select(MissionDB)
            .where(and_(*conditions))
            .order_by(MissionDB.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await db.execute(query)
        missions = list(result.scalars().all())
        return missions, total

    async def pause_mission(self, db: AsyncSession, mission_id: str, user_id: str) -> MissionDB:
        mission = await self._get_user_mission(db, mission_id, user_id)
        if not mission:
            raise ValueError("Mission not found")

        if not self._validate_transition(mission.status, MissionStatus.PAUSED.value, MISSION_TRANSITIONS):
            raise ValueError(f"Cannot pause mission in status '{mission.status}'")

        mission.status = MissionStatus.PAUSED.value
        mission.paused_at = datetime.now(tz=timezone.utc)

        task = self._running_missions.pop(mission_id, None)
        if task and not task.done():
            task.cancel()

        await self._emit_event(db, mission_id, "mission_paused", {"mission_id": mission_id})
        return mission

    async def resume_mission(self, db: AsyncSession, mission_id: str, user_id: str) -> MissionDB:
        mission = await self._get_user_mission(db, mission_id, user_id)
        if not mission:
            raise ValueError("Mission not found")

        if not self._validate_transition(mission.status, MissionStatus.RUNNING.value, MISSION_TRANSITIONS):
            raise ValueError(f"Cannot resume mission in status '{mission.status}'")

        worker_id = f"worker-{uuid.uuid4().hex[:8]}"
        if not await self._recovery_mgr.acquire_lease(db, mission.id, worker_id):
            raise ValueError("Cannot acquire mission lease")

        mission.status = MissionStatus.RUNNING.value
        mission.paused_at = None
        await db.commit()

        await self._emit_event(db, mission_id, "mission_resumed", {"mission_id": mission_id})

        exec_task = asyncio.create_task(self._execute_mission_loop(mission.id, user_id))
        self._running_missions[mission.id] = exec_task

        return mission

    async def cancel_mission(self, db: AsyncSession, mission_id: str, user_id: str) -> MissionDB:
        mission = await self._get_user_mission(db, mission_id, user_id)
        if not mission:
            raise ValueError("Mission not found")

        if not self._validate_transition(mission.status, MissionStatus.CANCELLED.value, MISSION_TRANSITIONS):
            raise ValueError(f"Cannot cancel mission in status '{mission.status}'")

        task = self._running_missions.pop(mission_id, None)
        if task and not task.done():
            task.cancel()

        self._executor.cancel_all()

        mission.status = MissionStatus.CANCELLED.value
        mission.cancelled_at = datetime.now(tz=timezone.utc)

        tasks = await self._get_mission_tasks(db, mission_id)
        for t in tasks:
            if t.status in (TaskStatus.PENDING.value, TaskStatus.READY.value, TaskStatus.RUNNING.value):
                t.status = TaskStatus.CANCELLED.value

        await self._emit_event(db, mission_id, "mission_cancelled", {"mission_id": mission_id})
        return mission

    async def get_mission_tasks(self, db: AsyncSession, mission_id: str, user_id: str) -> List[MissionTaskDB]:
        mission = await self._get_user_mission(db, mission_id, user_id)
        if not mission:
            raise ValueError("Mission not found")
        return await self._get_mission_tasks(db, mission_id)

    async def get_mission_executions(
        self, db: AsyncSession, mission_id: str, user_id: str, limit: int = 50, offset: int = 0
    ) -> List[MissionExecutionDB]:
        mission = await self._get_user_mission(db, mission_id, user_id)
        if not mission:
            raise ValueError("Mission not found")
        query = (
            select(MissionExecutionDB)
            .where(MissionExecutionDB.mission_id == mission_id)
            .order_by(MissionExecutionDB.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_mission_events(
        self, db: AsyncSession, mission_id: str, user_id: str, limit: int = 100
    ) -> List[MissionEventDB]:
        mission = await self._get_user_mission(db, mission_id, user_id)
        if not mission:
            raise ValueError("Mission not found")
        query = (
            select(MissionEventDB)
            .where(MissionEventDB.mission_id == mission_id)
            .order_by(MissionEventDB.created_at.desc())
            .limit(limit)
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    async def get_mission_checkpoints(self, db: AsyncSession, mission_id: str, user_id: str):
        mission = await self._get_user_mission(db, mission_id, user_id)
        if not mission:
            raise ValueError("Mission not found")
        return await self._checkpoint_mgr.list_checkpoints(db, mission_id)

    async def get_mission_stats(self, db: AsyncSession, user_id: str) -> Dict[str, Any]:
        base = [MissionDB.user_id == user_id]
        total = (await db.execute(select(func.count()).where(and_(*base)))).scalar() or 0
        active = (await db.execute(select(func.count()).where(and_(*base, MissionDB.status.in_([
            MissionStatus.RUNNING.value, MissionStatus.WAITING.value,
            MissionStatus.PLANNING.value, MissionStatus.READY.value,
        ]))))).scalar() or 0
        completed = (await db.execute(select(func.count()).where(and_(*base, MissionDB.status == MissionStatus.COMPLETED.value)))).scalar() or 0
        failed = (await db.execute(select(func.count()).where(and_(*base, MissionDB.status == MissionStatus.FAILED.value)))).scalar() or 0
        return {"total": total, "active": active, "completed": completed, "failed": failed}


def get_mission_service() -> MissionService:
    global _mission_service
    if _mission_service is None:
        _mission_service = MissionService()
    return _mission_service
