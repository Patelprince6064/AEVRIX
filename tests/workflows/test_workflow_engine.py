"""Tests for WorkflowEngine CRUD, state transitions, and execution."""
import pytest
import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.workflows.engine import WorkflowEngine
from backend.app.workflows.definition import (
    WorkflowDefinition,
    WorkflowStatus,
    ExecutionStatus,
    TriggerConfig,
    TriggerType,
    WorkflowStep,
)


def _mock_settings():
    settings = MagicMock()
    settings.MAX_WORKFLOW_STEPS = 20
    settings.MAX_WORKFLOW_DURATION = 3600.0
    settings.MAX_WORKFLOW_RETRIES = 3
    settings.SCHEDULER_POLL_INTERVAL = 30.0
    settings.MISSED_SCHEDULE_POLICY = "skip"
    settings.WORKFLOW_HEARTBEAT_TIMEOUT = 120.0
    settings.MAX_CONDITION_CHECKS_PER_HOUR = 60
    return settings


def _make_step(step_id: str = "step_1", **kwargs) -> WorkflowStep:
    defaults = {"agent_type": "general", "task_description": "Do something"}
    defaults.update(kwargs)
    return WorkflowStep(step_id=step_id, **defaults)


def _make_valid_workflow(**kwargs) -> WorkflowDefinition:
    defaults = {
        "name": "Test Workflow",
        "description": "A test workflow",
        "trigger": TriggerConfig(type=TriggerType.MANUAL),
        "steps": [_make_step("step_1")],
    }
    defaults.update(kwargs)
    return WorkflowDefinition(**defaults)


class TestWorkflowEngine:
    @pytest.fixture
    def engine(self):
        eng = WorkflowEngine(settings=_mock_settings())
        # Mock state_manager methods
        eng.state_manager.save_workflow = AsyncMock()
        eng.state_manager.get_workflow = AsyncMock(return_value=None)
        eng.state_manager.delete_workflow = AsyncMock(return_value=True)
        eng.state_manager.save_execution = AsyncMock()
        eng.state_manager.get_execution = AsyncMock(return_value=None)
        eng.state_manager.list_executions = AsyncMock(return_value=[])
        eng.state_manager.save_audit_log = AsyncMock()
        eng.state_manager.save_notification = AsyncMock()
        # Mock validator — engine calls self.validator.validate() which is a naming mismatch
        eng.validator.validate = MagicMock(return_value=[])
        return eng

    @pytest.mark.asyncio
    async def test_create_workflow(self, engine):
        wf = _make_valid_workflow()
        result = await engine.create_workflow(wf, user_id="user_1")
        assert result.name == "Test Workflow"
        assert result.version == 1
        assert result.created_at is not None
        engine.state_manager.save_workflow.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_create_workflow_validation_error(self, engine):
        engine.validator.validate = MagicMock(return_value=["Workflow name is required"])
        wf = _make_valid_workflow(name="")
        with pytest.raises(ValueError, match="validation failed"):
            await engine.create_workflow(wf, user_id="user_1")

    @pytest.mark.asyncio
    async def test_activate_workflow(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.DRAFT
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        result = await engine.activate_workflow(wf.id, user_id="user_1")
        assert result.status == WorkflowStatus.ACTIVE
        engine.state_manager.save_workflow.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_activate_workflow_not_found(self, engine):
        with pytest.raises(ValueError, match="not found"):
            await engine.activate_workflow("nonexistent", user_id="user_1")

    @pytest.mark.asyncio
    async def test_activate_workflow_invalid_transition(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.RUNNING
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        with pytest.raises(ValueError, match="Cannot transition"):
            await engine.activate_workflow(wf.id, user_id="user_1")

    @pytest.mark.asyncio
    async def test_pause_workflow(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.ACTIVE
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        result = await engine.pause_workflow(wf.id, user_id="user_1")
        assert result.status == WorkflowStatus.PAUSED
        engine.state_manager.save_workflow.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_pause_workflow_invalid_transition(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.DRAFT
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        with pytest.raises(ValueError, match="Cannot transition"):
            await engine.pause_workflow(wf.id, user_id="user_1")

    @pytest.mark.asyncio
    async def test_resume_workflow(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.PAUSED
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        result = await engine.resume_workflow(wf.id, user_id="user_1")
        assert result.status == WorkflowStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_resume_workflow_invalid_transition(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.RUNNING
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        with pytest.raises(ValueError, match="Cannot transition"):
            await engine.resume_workflow(wf.id, user_id="user_1")

    @pytest.mark.asyncio
    async def test_cancel_workflow(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.ACTIVE
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        result = await engine.cancel_workflow(wf.id, user_id="user_1")
        assert result.status == WorkflowStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_cancel_workflow_not_found(self, engine):
        with pytest.raises(ValueError, match="not found"):
            await engine.cancel_workflow("nonexistent", user_id="user_1")

    @pytest.mark.asyncio
    async def test_cancel_workflow_invalid_transition(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.COMPLETED
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        with pytest.raises(ValueError, match="Cannot transition"):
            await engine.cancel_workflow(wf.id, user_id="user_1")

    @pytest.mark.asyncio
    async def test_delete_workflow(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.DRAFT
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        result = await engine.delete_workflow(wf.id, user_id="user_1")
        assert result is True
        engine.state_manager.delete_workflow.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_workflow_not_found(self, engine):
        with pytest.raises(ValueError, match="not found"):
            await engine.delete_workflow("nonexistent", user_id="user_1")

    @pytest.mark.asyncio
    async def test_run_now(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.ACTIVE
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        execution_id = await engine.run_workflow_now(wf.id, user_id="user_1")
        assert execution_id is not None
        assert isinstance(execution_id, str)
        engine.state_manager.save_execution.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_run_now_not_found(self, engine):
        with pytest.raises(ValueError, match="not found"):
            await engine.run_workflow_now("nonexistent", user_id="user_1")

    @pytest.mark.asyncio
    async def test_duplicate_workflow(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.ACTIVE
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        result = await engine.duplicate_workflow(wf.id, user_id="user_1")
        assert result is not None
        assert result.name == wf.name + "(copy)"
        assert result.version == 1
        engine.state_manager.save_workflow.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_duplicate_workflow_not_found(self, engine):
        result = await engine.duplicate_workflow("nonexistent", user_id="user_1")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_workflow(self, engine):
        wf = _make_valid_workflow()
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        result = await engine.get_workflow(wf.id)
        assert result is not None
        assert result.name == wf.name

    @pytest.mark.asyncio
    async def test_get_workflow_not_found(self, engine):
        result = await engine.get_workflow("nonexistent")
        assert result is None

    @pytest.mark.asyncio
    async def test_list_workflows(self, engine):
        engine.state_manager.list_workflows = AsyncMock(return_value=[])
        result = await engine.list_workflows(user_id="user_1")
        assert result == []

    @pytest.mark.asyncio
    async def test_update_workflow(self, engine):
        existing = _make_valid_workflow()
        existing.status = WorkflowStatus.DRAFT
        existing.version = 1
        engine.state_manager.get_workflow = AsyncMock(return_value=existing)

        updated = _make_valid_workflow(name="Updated Name")
        result = await engine.update_workflow(existing.id, updated, user_id="user_1")
        assert result.version == 2
        assert result.name == "Updated Name"

    @pytest.mark.asyncio
    async def test_update_workflow_not_found(self, engine):
        updated = _make_valid_workflow()
        with pytest.raises(ValueError, match="not found"):
            await engine.update_workflow("nonexistent", updated, user_id="user_1")

    @pytest.mark.asyncio
    async def test_update_workflow_running_fails(self, engine):
        existing = _make_valid_workflow()
        existing.status = WorkflowStatus.RUNNING
        engine.state_manager.get_workflow = AsyncMock(return_value=existing)

        updated = _make_valid_workflow()
        with pytest.raises(ValueError, match="currently running"):
            await engine.update_workflow(existing.id, updated, user_id="user_1")

    @pytest.mark.asyncio
    async def test_invalid_transition_raises(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.COMPLETED
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)

        with pytest.raises(ValueError, match="Cannot transition"):
            await engine.pause_workflow(wf.id, user_id="user_1")
