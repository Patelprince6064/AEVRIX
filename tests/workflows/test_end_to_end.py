"""End-to-end tests for NOVA Agent Phase 15 workflow lifecycle."""
import pytest
import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

from backend.app.workflows.engine import WorkflowEngine
from backend.app.workflows.definition import (
    WorkflowDefinition,
    WorkflowStatus,
    ExecutionStatus,
    TriggerConfig,
    TriggerType,
    ScheduleFrequency,
    WorkflowStep,
    ConditionConfig,
)
from backend.app.workflows.execution import WorkflowExecutionManager, WorkflowContext, StepResult
from backend.app.workflows.validator import WorkflowValidator
from backend.app.workflows.triggers import TriggerEngine
from backend.app.workflows.conditions import ConditionEngine
from backend.app.workflows.recovery import RecoveryManager
from backend.app.workflows.state import WorkflowStateManager
from backend.app.workflows.manager import WorkflowManager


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


def _make_step(step_id: str = "step_1", on_failure: str = "fail", **kwargs) -> WorkflowStep:
    defaults = {"agent_type": "general", "task_description": "Do something"}
    defaults.update(kwargs)
    defaults["on_failure"] = on_failure
    return WorkflowStep(step_id=step_id, **defaults)


def _make_valid_workflow(**kwargs) -> WorkflowDefinition:
    defaults = {
        "name": "Test Workflow",
        "description": "A test workflow",
        "trigger": TriggerConfig(type=TriggerType.MANUAL),
        "steps": [_make_step("step_1"), _make_step("step_2"), _make_step("step_3")],
    }
    defaults.update(kwargs)
    return WorkflowDefinition(**defaults)


class TestCompleteWorkflowLifecycle:
    @pytest.mark.asyncio
    async def test_complete_workflow_lifecycle(self):
        wf = _make_valid_workflow()
        validator = WorkflowValidator(settings=_mock_settings())
        state_mgr = WorkflowStateManager()

        # Validate
        errors = validator.validate_definition(wf)
        assert errors == []

        # Simulate lifecycle: draft -> active -> running -> completed
        wf.status = WorkflowStatus.DRAFT
        await state_mgr.save_workflow(wf)

        # Verify saved
        saved = await state_mgr.get_workflow(wf.id)
        assert saved is not None
        assert saved.name == "Test Workflow"

        # Activate
        wf.status = WorkflowStatus.ACTIVE
        await state_mgr.save_workflow(wf)

        # Run
        wf.status = WorkflowStatus.RUNNING
        await state_mgr.save_workflow(wf)

        # Complete
        wf.status = WorkflowStatus.COMPLETED
        await state_mgr.save_workflow(wf)

        # Verify final state persisted
        saved = await state_mgr.get_workflow(wf.id)
        assert saved is not None
        assert saved.version == 1

    @pytest.mark.asyncio
    async def test_scheduled_workflow_with_condition(self):
        trigger = TriggerConfig(
            type=TriggerType.SCHEDULE,
            schedule_frequency=ScheduleFrequency.DAILY,
            schedule_time="08:00",
        )
        conditions = [
            ConditionConfig(condition_type="equals", target="status", value="ready"),
        ]
        wf = _make_valid_workflow(trigger=trigger, conditions=conditions)
        wf.status = WorkflowStatus.ACTIVE

        # Verify trigger calculates next run
        engine = TriggerEngine(settings=_mock_settings())
        now = datetime(2026, 3, 15, 6, 0, tzinfo=timezone.utc)
        next_run = engine.calculate_next_run(wf.trigger, reference_time=now)
        assert next_run is not None
        assert next_run.hour == 8

        # Verify condition is evaluated
        cond_engine = ConditionEngine(settings=_mock_settings())
        result = await cond_engine.check_condition(conditions[0], "ready")
        assert result["triggered"] is True

    @pytest.mark.asyncio
    async def test_workflow_pause_resume_during_execution(self):
        wf = _make_valid_workflow()
        state_mgr = WorkflowStateManager()
        wf.status = WorkflowStatus.ACTIVE
        await state_mgr.save_workflow(wf)

        # Verify saved as active
        saved = await state_mgr.get_workflow(wf.id)
        assert saved is not None

        # Simulate pause
        wf.status = WorkflowStatus.PAUSED
        await state_mgr.save_workflow(wf)

        saved = await state_mgr.get_workflow(wf.id)
        assert saved is not None

        # Resume
        wf.status = WorkflowStatus.ACTIVE
        await state_mgr.save_workflow(wf)

        saved = await state_mgr.get_workflow(wf.id)
        assert saved is not None

    @pytest.mark.asyncio
    async def test_workflow_retry_after_failure(self):
        wf = _make_valid_workflow(max_retries=2)
        state_mgr = WorkflowStateManager()
        wf.status = WorkflowStatus.ACTIVE
        await state_mgr.save_workflow(wf)

        # Simulate failure
        wf.status = WorkflowStatus.FAILED
        await state_mgr.save_workflow(wf)

        saved = await state_mgr.get_workflow(wf.id)
        assert saved is not None

        # Retry -> reactivate
        wf.status = WorkflowStatus.ACTIVE
        await state_mgr.save_workflow(wf)

        saved = await state_mgr.get_workflow(wf.id)
        assert saved is not None

    @pytest.mark.asyncio
    async def test_natural_language_workflow_creation(self):
        mgr = WorkflowManager(settings=_mock_settings())
        wf = await mgr.create_workflow_from_natural_language(
            description="Research AI news every day, analyze data, and summarize findings",
            user_id="user_1",
        )
        assert wf.name is not None
        assert len(wf.steps) > 0
        # Should detect daily schedule
        assert wf.trigger.type == TriggerType.SCHEDULE

    @pytest.mark.asyncio
    async def test_natural_language_weekly(self):
        mgr = WorkflowManager(settings=_mock_settings())
        wf = await mgr.create_workflow_from_natural_language(
            description="Every monday check news and send summary",
            user_id="user_1",
        )
        assert wf.trigger.type == TriggerType.SCHEDULE
        assert wf.trigger.schedule_frequency == ScheduleFrequency.WEEKLY

    @pytest.mark.asyncio
    async def test_natural_language_condition(self):
        mgr = WorkflowManager(settings=_mock_settings())
        wf = await mgr.create_workflow_from_natural_language(
            description="When cpu usage is high, notify me",
            user_id="user_1",
        )
        assert wf.trigger.type == TriggerType.CONDITION

    @pytest.mark.asyncio
    async def test_natural_language_manual_fallback(self):
        mgr = WorkflowManager(settings=_mock_settings())
        wf = await mgr.create_workflow_from_natural_language(
            description="Do some general task",
            user_id="user_1",
        )
        assert wf.trigger.type == TriggerType.MANUAL

    @pytest.mark.asyncio
    async def test_full_execution_flow(self):
        wf = _make_valid_workflow()
        settings = _mock_settings()
        exec_mgr = WorkflowExecutionManager(settings)
        context = WorkflowContext(workflow_id=wf.id, execution_id="exec_1", user_id="u1")

        # Execute all steps via DAG
        result = await exec_mgr.execute_dag(wf, "exec_1", context)
        assert result["total_steps"] >= 3
        assert result["status"] == "completed"
        assert result["completed"] == 3

        # Check checkpoints
        checkpoints = exec_mgr.checkpoint_manager.list_checkpoints("exec_1")
        assert len(checkpoints) >= 3

    @pytest.mark.asyncio
    async def test_execution_with_failure_policy_skip(self):
        steps = [
            _make_step("s1"),
            _make_step("s2", on_failure="skip"),
            _make_step("s3"),
        ]
        settings = _mock_settings()
        exec_mgr = WorkflowExecutionManager(settings)

        wf = WorkflowDefinition(
            name="Skip Test",
            trigger=TriggerConfig(type=TriggerType.MANUAL),
            steps=steps,
        )
        context = WorkflowContext(workflow_id=wf.id, execution_id="exec_2", user_id="u1")
        result = await exec_mgr.execute_dag(wf, "exec_2", context)
        assert result["total_steps"] == 3

    @pytest.mark.asyncio
    async def test_execution_with_failure_policy_retry(self):
        steps = [_make_step("s1", on_failure="retry")]
        settings = _mock_settings()
        exec_mgr = WorkflowExecutionManager(settings)

        wf = WorkflowDefinition(
            name="Retry Test",
            trigger=TriggerConfig(type=TriggerType.MANUAL),
            steps=steps,
        )
        context = WorkflowContext(workflow_id=wf.id, execution_id="exec_3", user_id="u1")
        result = await exec_mgr.execute_dag(wf, "exec_3", context)
        assert result["total_steps"] >= 1

    @pytest.mark.asyncio
    async def test_recovery_flow(self):
        settings = _mock_settings()
        recovery = RecoveryManager(settings)

        # Detect stale
        now = datetime.now(tz=timezone.utc)
        executions = [
            {"id": "exec_1", "status": "running", "last_heartbeat": None},
        ]
        stale = await recovery.detect_stale_executions(executions)
        assert len(stale) == 1

        # Classify
        classification = await recovery.classify_failure("Connection timeout")
        assert classification["category"] == "timeout"

        # Calculate delay
        delay = await recovery.calculate_retry_delay(1)
        assert delay > 0

    @pytest.mark.asyncio
    async def test_condition_workflow_full_check(self):
        conditions = [
            ConditionConfig(condition_type="equals", target="status", value="active", debounce_minutes=0, check_interval_minutes=0),
            ConditionConfig(condition_type="greater_than", target="cpu", value=80, debounce_minutes=0, check_interval_minutes=0),
        ]
        settings = _mock_settings()
        cond_engine = ConditionEngine(settings)

        async def get_value(target):
            values = {"status": "active", "cpu": 90}
            return values.get(target)

        result = await cond_engine.check_workflow_conditions(conditions, get_value)
        assert result["all_met"] is True
        assert len(result["results"]) == 2

    @pytest.mark.asyncio
    async def test_trigger_engine_full_schedule(self):
        settings = _mock_settings()
        engine = TriggerEngine(settings)

        # Daily
        daily = TriggerConfig(type=TriggerType.SCHEDULE, schedule_frequency=ScheduleFrequency.DAILY, schedule_time="09:00")
        now = datetime(2026, 3, 15, 7, 0, tzinfo=timezone.utc)
        next_run = engine.calculate_next_run(daily, reference_time=now)
        assert next_run.hour == 9
        assert next_run > now

        # Weekly
        weekly = TriggerConfig(type=TriggerType.SCHEDULE, schedule_frequency=ScheduleFrequency.WEEKLY, schedule_day="wednesday", schedule_time="10:00")
        next_run = engine.calculate_next_run(weekly, reference_time=now)
        assert next_run.weekday() == 2  # Wednesday

        # Monthly
        monthly = TriggerConfig(type=TriggerType.SCHEDULE, schedule_frequency=ScheduleFrequency.MONTHLY, schedule_time="08:00")
        next_run = engine.calculate_next_run(monthly, reference_time=now)
        assert next_run.month == 4
        assert next_run.day == 1

    @pytest.mark.asyncio
    async def test_validator_full_definition(self):
        settings = _mock_settings()
        validator = WorkflowValidator(settings)

        # Valid workflow
        wf = _make_valid_workflow()
        errors = validator.validate_definition(wf)
        assert errors == []

        # Invalid - empty name
        bad = _make_valid_workflow(name="")
        errors = validator.validate_definition(bad)
        assert len(errors) > 0

    @pytest.mark.asyncio
    async def test_duplicate_workflow_flow(self):
        state_mgr = WorkflowStateManager()
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.DRAFT
        await state_mgr.save_workflow(wf)

        # Get original
        saved = await state_mgr.get_workflow(wf.id)
        assert saved is not None

        # Simulate duplication by creating new with same data
        import uuid
        new_id = str(uuid.uuid4())
        new_wf = _make_valid_workflow(name=wf.name + "(copy)")
        new_wf.id = new_id
        new_wf.status = WorkflowStatus.DRAFT
        await state_mgr.save_workflow(new_wf)

        original = await state_mgr.get_workflow(wf.id)
        copy = await state_mgr.get_workflow(new_id)
        assert original is not None
        assert copy is not None
        assert copy.name == wf.name + "(copy)"
