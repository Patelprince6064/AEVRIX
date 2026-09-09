"""Comprehensive tests for Phase 21: Long-Running Autonomous Agent Engine."""
import asyncio
import json
import pytest
import pytest_asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    MissionDB, MissionTaskDB, MissionExecutionDB, MissionCheckpointDB, MissionEventDB,
)
from backend.app.mission.models import (
    MissionStatus, TaskStatus, MissionPriority, VerificationStatus,
    MissionPlan, MissionEvent, MISSION_TRANSITIONS, TASK_TRANSITIONS,
)
from backend.app.mission.planner import MissionPlanner
from backend.app.mission.executor import TaskExecutor
from backend.app.mission.checkpoint import CheckpointManager
from backend.app.mission.recovery import RecoveryManager
from backend.app.mission.events import MissionEventBus, get_mission_event_bus
from backend.app.mission.service import MissionService, get_mission_service
from backend.app.schemas.mission import (
    MissionCreateRequest, MissionUpdateRequest, MissionResponse,
    MissionListResponse, MissionStatsResponse,
)


# ─── Test 1: Mission State Machine ──────────────────────────────────────────

class TestMissionStateMachine:
    """Test mission state transitions."""

    def test_valid_transitions(self):
        assert MissionStatus.PLANNING in MISSION_TRANSITIONS[MissionStatus.DRAFT]
        assert MissionStatus.CANCELLED in MISSION_TRANSITIONS[MissionStatus.DRAFT]

    def test_running_transitions(self):
        valid = MISSION_TRANSITIONS[MissionStatus.RUNNING]
        assert MissionStatus.WAITING in valid
        assert MissionStatus.PAUSED in valid
        assert MissionStatus.COMPLETED in valid
        assert MissionStatus.FAILED in valid
        assert MissionStatus.REPLANNING in valid

    def test_completed_is_terminal(self):
        assert MISSION_TRANSITIONS[MissionStatus.COMPLETED] == []

    def test_cancelled_is_terminal(self):
        assert MISSION_TRANSITIONS[MissionStatus.CANCELLED] == []

    def test_task_transitions(self):
        assert TaskStatus.RUNNING in TASK_TRANSITIONS[TaskStatus.READY]
        assert TaskStatus.COMPLETED in TASK_TRANSITIONS[TaskStatus.RUNNING]
        assert TaskStatus.FAILED in TASK_TRANSITIONS[TaskStatus.RUNNING]

    def test_completed_task_is_terminal(self):
        assert TASK_TRANSITIONS[TaskStatus.COMPLETED] == []


# ─── Test 2: Mission Plan ───────────────────────────────────────────────────

class TestMissionPlan:
    """Test mission plan creation and management."""

    @pytest.mark.asyncio
    async def test_create_plan_research(self):
        planner = MissionPlanner()
        plan = await planner.create_plan(
            objective="Research AI agent frameworks and create a PDF report",
            description="Test",
        )
        assert len(plan.tasks) > 0
        assert plan.version == 1

    @pytest.mark.asyncio
    async def test_create_plan_generic(self):
        planner = MissionPlanner()
        plan = await planner.create_plan(objective="Do something amazing")
        assert len(plan.tasks) > 0

    def test_plan_to_dict(self):
        plan = MissionPlan(tasks=[{"id": "1", "title": "test"}], version=2)
        d = plan.to_dict()
        assert d["version"] == 2
        assert len(d["tasks"]) == 1

    def test_plan_from_dict(self):
        data = {"tasks": [{"id": "1"}], "version": 3, "metadata": {"key": "val"}}
        plan = MissionPlan.from_dict(data)
        assert plan.version == 3
        assert plan.metadata["key"] == "val"

    def test_get_ready_tasks(self):
        plan = MissionPlan(tasks=[
            {"id": "a", "status": "completed", "dependencies": []},
            {"id": "b", "status": "pending", "dependencies": ["a"]},
            {"id": "c", "status": "pending", "dependencies": ["b"]},
        ])
        ready = plan.get_ready_tasks(["a"])
        assert len(ready) == 1
        assert ready[0]["id"] == "b"

    def test_get_task_by_id(self):
        plan = MissionPlan(tasks=[
            {"id": "a", "title": "Task A"},
            {"id": "b", "title": "Task B"},
        ])
        task = plan.get_task_by_id("b")
        assert task["title"] == "Task B"
        assert plan.get_task_by_id("z") is None


# ─── Test 3: Task Executor ──────────────────────────────────────────────────

class TestTaskExecutor:
    """Test task execution and verification."""

    @pytest.mark.asyncio
    async def test_execute_task_success(self):
        executor = TaskExecutor()
        task = {"id": "t1", "title": "Test task", "verification": {"type": "content_exists", "min_length": 5}}
        result = await executor.execute_task(task, {"mission_id": "m1"})
        assert result["status"] == "completed"
        assert result["verification"]["passed"] is True

    @pytest.mark.asyncio
    async def test_execute_task_with_agent(self):
        executor = TaskExecutor()
        mock_agent = AsyncMock(return_value={"output": "Agent result", "tool_calls_used": 2, "model_calls_used": 1})
        task = {"id": "t1", "title": "Test", "verification": {}}
        result = await executor.execute_task(task, {}, agent_executor=mock_agent)
        assert result["status"] == "completed"
        assert result["tool_calls_used"] == 2
        mock_agent.assert_called_once()

    @pytest.mark.asyncio
    async def test_cancel_task(self):
        executor = TaskExecutor()
        task_coro = asyncio.sleep(10)
        task_obj = asyncio.create_task(task_coro)
        executor._active_executions["t1"] = task_obj
        assert executor.cancel_task("t1") is True

    def test_cancel_all(self):
        executor = TaskExecutor()
        executor._active_executions["a"] = MagicMock()
        executor._active_executions["b"] = MagicMock()
        count = executor.cancel_all()
        assert count == 2


# ─── Test 4: Checkpoint Manager ─────────────────────────────────────────────

class TestCheckpointManager:
    """Test checkpointing system."""

    @pytest.mark.asyncio
    async def test_save_and_retrieve_checkpoint(self, test_session: AsyncSession):
        mgr = CheckpointManager()

        mission = MissionDB(
            user_id="user1",
            title="Test Mission",
            objective="Test",
            status="running",
            plan_json=json.dumps({"tasks": []}),
        )
        test_session.add(mission)
        await test_session.flush()

        task = MissionTaskDB(
            mission_id=mission.id,
            step_number=1,
            title="Task 1",
            status="completed",
            result_json=json.dumps({"output": "done"}),
        )
        test_session.add(task)
        await test_session.flush()

        checkpoint = await mgr.save_checkpoint(test_session, mission, [task])
        assert checkpoint.checkpoint_number == 1
        assert checkpoint.mission_status == "running"

        latest = await mgr.get_latest_checkpoint(test_session, mission.id)
        assert latest is not None
        assert latest.checkpoint_number == 1

        state = await mgr.restore_from_checkpoint(test_session, latest)
        assert task.id in state["completed_tasks"]
        assert state["plan_version"] == 1

    @pytest.mark.asyncio
    async def test_list_checkpoints(self, test_session: AsyncSession):
        mgr = CheckpointManager()
        mission = MissionDB(user_id="u1", title="T", objective="O", status="running")
        test_session.add(mission)
        await test_session.flush()

        await mgr.save_checkpoint(test_session, mission, [])
        await mgr.save_checkpoint(test_session, mission, [])

        checkpoints = await mgr.list_checkpoints(test_session, mission.id)
        assert len(checkpoints) == 2


# ─── Test 5: Recovery Manager ───────────────────────────────────────────────

class TestRecoveryManager:
    """Test crash recovery and heartbeat systems."""

    @pytest.mark.asyncio
    async def test_acquire_lease(self, test_session: AsyncSession):
        mgr = RecoveryManager()
        mission = MissionDB(user_id="u1", title="T", objective="O", status="running")
        test_session.add(mission)
        await test_session.flush()

        acquired = await mgr.acquire_lease(test_session, mission.id, "worker-1")
        assert acquired is True

        await test_session.refresh(mission)
        assert mission.worker_id == "worker-1"
        assert mission.lease_until is not None

    @pytest.mark.asyncio
    async def test_heartbeat_update(self, test_session: AsyncSession):
        mgr = RecoveryManager()
        mission = MissionDB(user_id="u1", title="T", objective="O", status="running")
        test_session.add(mission)
        await test_session.flush()

        updated = await mgr.update_heartbeat(test_session, mission.id, "worker-1")
        assert updated is True

        await test_session.refresh(mission)
        assert mission.last_heartbeat is not None

    @pytest.mark.asyncio
    async def test_recover_incomplete_missions(self, test_session: AsyncSession):
        mgr = RecoveryManager()
        mission = MissionDB(
            user_id="u1", title="T", objective="O", status="running",
            lease_until=datetime.now(tz=timezone.utc) - timedelta(hours=1),
        )
        test_session.add(mission)
        await test_session.flush()

        recovered = await mgr.recover_incomplete_missions(test_session)
        assert len(recovered) == 1

    @pytest.mark.asyncio
    async def test_check_timeouts(self, test_session: AsyncSession):
        mgr = RecoveryManager()
        mission = MissionDB(
            user_id="u1", title="T", objective="O", status="running",
            started_at=datetime.now(tz=timezone.utc) - timedelta(hours=2),
            max_runtime=60.0,
        )
        test_session.add(mission)
        await test_session.flush()

        timed_out = await mgr.check_timeouts(test_session)
        assert len(timed_out) == 1

        await test_session.refresh(mission)
        assert mission.status == MissionStatus.TIMED_OUT.value


# ─── Test 6: Event Bus ──────────────────────────────────────────────────────

class TestEventBus:
    """Test SSE event system."""

    @pytest.mark.asyncio
    async def test_emit_and_subscribe(self):
        bus = MissionEventBus()
        received = []

        async def handler(data):
            received.append(data)

        bus.subscribe("m1", handler)
        await bus.emit("test_event", {"key": "value"}, "m1")
        assert len(received) == 1
        assert "test_event" in received[0]

    @pytest.mark.asyncio
    async def test_unsubscribe(self):
        bus = MissionEventBus()
        received = []

        async def handler(data):
            received.append(data)

        bus.subscribe("m1", handler)
        bus.unsubscribe("m1", handler)
        await bus.emit("test_event", {}, "m1")
        assert len(received) == 0

    @pytest.mark.asyncio
    async def test_global_subscribe(self):
        bus = MissionEventBus()
        received = []

        def handler(data):
            received.append(data)

        bus.subscribe_global(handler)
        await bus.emit("test_event", {"mission_id": "m1"}, "m1")
        assert len(received) == 1

    @pytest.mark.asyncio
    async def test_event_to_sse(self):
        event = MissionEvent("test_type", {"key": "val"})
        sse = event.to_sse()
        assert sse.startswith("data: ")
        assert "test_type" in sse


# ─── Test 7: Mission Service (Unit Tests) ───────────────────────────────────

class TestMissionService:
    """Test mission service operations."""

    @pytest.mark.asyncio
    async def test_create_mission(self, test_session: AsyncSession):
        service = MissionService()
        mission = await service.create_mission(
            db=test_session,
            user_id="user1",
            objective="Test objective",
            title="Test Mission",
        )
        assert mission.id is not None
        assert mission.status == MissionStatus.DRAFT.value
        assert mission.objective == "Test objective"

    @pytest.mark.asyncio
    async def test_plan_mission(self, test_session: AsyncSession):
        service = MissionService()
        mission = await service.create_mission(
            db=test_session, user_id="user1", objective="Research AI"
        )
        planned = await service.plan_mission(test_session, mission.id, "user1")
        assert planned.status == MissionStatus.READY.value
        assert planned.total_steps > 0

    @pytest.mark.asyncio
    async def test_pause_and_resume(self, test_session: AsyncSession):
        service = MissionService()
        mission = await service.create_mission(
            db=test_session, user_id="user1", objective="Test"
        )
        await service.plan_mission(test_session, mission.id, "user1")

        mission.status = MissionStatus.RUNNING.value
        await test_session.flush()

        paused = await service.pause_mission(test_session, mission.id, "user1")
        assert paused.status == MissionStatus.PAUSED.value

        resumed = await service.resume_mission(test_session, mission.id, "user1")
        assert resumed.status == MissionStatus.RUNNING.value

    @pytest.mark.asyncio
    async def test_cancel_mission(self, test_session: AsyncSession):
        service = MissionService()
        mission = await service.create_mission(
            db=test_session, user_id="user1", objective="Test"
        )
        await service.plan_mission(test_session, mission.id, "user1")

        cancelled = await service.cancel_mission(test_session, mission.id, "user1")
        assert cancelled.status == MissionStatus.CANCELLED.value
        assert cancelled.cancelled_at is not None

    @pytest.mark.asyncio
    async def test_user_isolation(self, test_session: AsyncSession):
        service = MissionService()
        mission = await service.create_mission(
            db=test_session, user_id="user1", objective="Private"
        )
        result = await service.get_mission(test_session, mission.id, "user2")
        assert result is None

    @pytest.mark.asyncio
    async def test_list_missions(self, test_session: AsyncSession):
        service = MissionService()
        await service.create_mission(db=test_session, user_id="u1", objective="A")
        await service.create_mission(db=test_session, user_id="u1", objective="B")
        await service.create_mission(db=test_session, user_id="u2", objective="C")

        missions, total = await service.list_missions(test_session, "u1")
        assert total == 2

    @pytest.mark.asyncio
    async def test_get_stats(self, test_session: AsyncSession):
        service = MissionService()
        await service.create_mission(db=test_session, user_id="u1", objective="A")
        stats = await service.get_mission_stats(test_session, "u1")
        assert stats["total"] == 1


# ─── Test 8: API Routes ─────────────────────────────────────────────────────

class TestMissionAPI:
    """Test mission REST API endpoints."""

    @pytest.mark.asyncio
    async def test_create_mission(self, authenticated_client):
        response = await authenticated_client.post("/api/missions/", json={
            "objective": "Research AI frameworks",
            "priority": "normal",
        })
        assert response.status_code == 201
        data = response.json()
        assert data["objective"] == "Research AI frameworks"
        assert data["status"] == "draft"

    @pytest.mark.asyncio
    async def test_list_missions(self, authenticated_client):
        await authenticated_client.post("/api/missions/", json={"objective": "Test 1"})
        await authenticated_client.post("/api/missions/", json={"objective": "Test 2"})

        response = await authenticated_client.get("/api/missions/")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 2

    @pytest.mark.asyncio
    async def test_get_mission(self, authenticated_client):
        create_resp = await authenticated_client.post("/api/missions/", json={"objective": "Test"})
        mission_id = create_resp.json()["id"]

        response = await authenticated_client.get(f"/api/missions/{mission_id}")
        assert response.status_code == 200
        assert response.json()["id"] == mission_id

    @pytest.mark.asyncio
    async def test_plan_mission(self, authenticated_client):
        create_resp = await authenticated_client.post("/api/missions/", json={"objective": "Research AI"})
        mission_id = create_resp.json()["id"]

        response = await authenticated_client.post(f"/api/missions/{mission_id}/plan")
        assert response.status_code == 200
        assert response.json()["status"] == "ready"

    @pytest.mark.asyncio
    async def test_cancel_mission(self, authenticated_client):
        create_resp = await authenticated_client.post("/api/missions/", json={"objective": "Test"})
        mission_id = create_resp.json()["id"]

        response = await authenticated_client.post(f"/api/missions/{mission_id}/cancel")
        assert response.status_code == 200
        assert response.json()["status"] == "cancelled"

    @pytest.mark.asyncio
    async def test_preview_plan(self, authenticated_client):
        response = await authenticated_client.post("/api/missions/preview-plan", json={
            "objective": "Research and create a PDF report",
        })
        assert response.status_code == 200
        data = response.json()
        assert data["total_steps"] > 0

    @pytest.mark.asyncio
    async def test_get_stats(self, authenticated_client):
        response = await authenticated_client.get("/api/missions/stats")
        assert response.status_code == 200
        assert "total" in response.json()

    @pytest.mark.asyncio
    async def test_unauthorized_access(self, client):
        response = await client.get("/api/missions/")
        assert response.status_code in (401, 403)


# ─── Test 9: Schemas ────────────────────────────────────────────────────────

class TestSchemas:
    """Test Pydantic schemas."""

    def test_mission_create_request(self):
        req = MissionCreateRequest(objective="Test objective")
        assert req.priority == "normal"
        assert req.objective == "Test objective"

    def test_mission_create_request_validation(self):
        with pytest.raises(Exception):
            MissionCreateRequest(objective="")

    def test_mission_response(self):
        resp = MissionResponse(
            id="1", user_id="u1", title="T", objective="O", description="",
            status="running", priority="normal", plan_version=1,
            current_step=1, total_steps=5, progress=0.2,
            created_at=datetime.now(tz=timezone.utc),
            updated_at=datetime.now(tz=timezone.utc),
            max_runtime=3600, max_steps=50, max_tool_calls=200,
            max_model_calls=100, total_tool_calls=10,
            total_model_calls=5, total_subagents=0,
            replan_count=0, retry_count=0,
        )
        assert resp.status == "running"


# ─── Test 10: Config Settings ───────────────────────────────────────────────

class TestConfig:
    """Test Phase 21 configuration."""

    def test_mission_config_exists(self):
        from backend.app.core.config import get_settings
        settings = get_settings()
        assert hasattr(settings, "MISSIONS_ENABLED")
        assert hasattr(settings, "MAX_ACTIVE_MISSIONS_PER_USER")
        assert hasattr(settings, "MISSION_MAX_RUNTIME")
        assert hasattr(settings, "MISSION_MAX_STEPS")
        assert hasattr(settings, "MISSION_MAX_TOOL_CALLS")
        assert hasattr(settings, "MISSION_HEARTBEAT_TIMEOUT")
        assert hasattr(settings, "MISSION_MAX_REPLANS")

    def test_mission_config_defaults(self):
        from backend.app.core.config import get_settings
        settings = get_settings()
        assert settings.MISSIONS_ENABLED is True
        assert settings.MAX_ACTIVE_MISSIONS_PER_USER == 5
        assert settings.MISSION_MAX_RUNTIME == 3600.0
        assert settings.MISSION_MAX_STEPS == 50


# ─── Test 11: DB Models ─────────────────────────────────────────────────────

class TestDBModels:
    """Test database models for missions."""

    @pytest.mark.asyncio
    async def test_mission_creation(self, test_session: AsyncSession):
        mission = MissionDB(
            user_id="u1", title="Test", objective="Objective",
            status="draft", priority="normal",
        )
        test_session.add(mission)
        await test_session.flush()
        assert mission.id is not None
        assert mission.created_at is not None

    @pytest.mark.asyncio
    async def test_mission_task_creation(self, test_session: AsyncSession):
        mission = MissionDB(user_id="u1", title="T", objective="O", status="draft")
        test_session.add(mission)
        await test_session.flush()

        task = MissionTaskDB(
            mission_id=mission.id,
            step_number=1,
            title="Task 1",
            status="pending",
        )
        test_session.add(task)
        await test_session.flush()
        assert task.id is not None

    @pytest.mark.asyncio
    async def test_mission_execution_creation(self, test_session: AsyncSession):
        mission = MissionDB(user_id="u1", title="T", objective="O", status="running")
        test_session.add(mission)
        await test_session.flush()

        task = MissionTaskDB(mission_id=mission.id, step_number=1, title="T", status="running")
        test_session.add(task)
        await test_session.flush()

        execution = MissionExecutionDB(
            mission_id=mission.id,
            task_id=task.id,
            attempt_number=1,
            status="running",
        )
        test_session.add(execution)
        await test_session.flush()
        assert execution.id is not None

    @pytest.mark.asyncio
    async def test_mission_event_creation(self, test_session: AsyncSession):
        mission = MissionDB(user_id="u1", title="T", objective="O", status="draft")
        test_session.add(mission)
        await test_session.flush()

        event = MissionEventDB(
            mission_id=mission.id,
            event_type="mission_created",
            data_json=json.dumps({"key": "value"}),
        )
        test_session.add(event)
        await test_session.flush()
        assert event.id is not None


# ─── Test 12: Replanning ───────────────────────────────────────────────────

class TestReplanning:
    """Test adaptive replanning."""

    @pytest.mark.asyncio
    async def test_replan_creates_new_tasks(self):
        planner = MissionPlanner()
        plan = await planner.replan(
            mission_id="m1",
            objective="Research AI",
            completed_tasks=[{"id": "t1", "title": "Research"}],
            failed_task={"id": "t2", "title": "Analyze", "description": "Failed analysis"},
            plan_version=1,
        )
        assert plan.version == 2
        assert len(plan.tasks) > 0

    @pytest.mark.asyncio
    async def test_replan_preserves_completed(self):
        planner = MissionPlanner()
        plan = await planner.replan(
            mission_id="m1",
            objective="Test",
            completed_tasks=[{"id": "t1", "title": "Done"}],
            plan_version=3,
        )
        assert plan.version == 4


# ─── Test 13: Resource Limits ───────────────────────────────────────────────

class TestResourceLimits:
    """Test resource limit enforcement."""

    @pytest.mark.asyncio
    async def test_max_active_missions_per_user(self, test_session: AsyncSession):
        service = MissionService()
        for i in range(5):
            m = await service.create_mission(
                db=test_session, user_id="u1", objective=f"Test {i}"
            )
            m.status = MissionStatus.RUNNING.value
        await test_session.flush()

        with pytest.raises(ValueError, match="Maximum active missions"):
            await service.create_mission(
                db=test_session, user_id="u1", objective="Should fail"
            )


# ─── Test 14: Duplicate Execution Prevention ────────────────────────────────

class TestIdempotency:
    """Test idempotency of operations."""

    @pytest.mark.asyncio
    async def test_cannot_plan_twice(self, test_session: AsyncSession):
        service = MissionService()
        mission = await service.create_mission(
            db=test_session, user_id="user1", objective="Test"
        )
        await test_session.commit()
        await service.plan_mission(test_session, mission.id, "user1")
        await test_session.commit()

        with pytest.raises(ValueError):
            await service.plan_mission(test_session, mission.id, "user1")

    @pytest.mark.asyncio
    async def test_cannot_cancel_completed(self, test_session: AsyncSession):
        service = MissionService()
        mission = await service.create_mission(
            db=test_session, user_id="user1", objective="Test"
        )
        await test_session.commit()

        mission.status = MissionStatus.COMPLETED.value
        await test_session.commit()
        await test_session.refresh(mission)

        with pytest.raises(ValueError, match="Cannot"):
            await service.cancel_mission(test_session, mission.id, "user1")
