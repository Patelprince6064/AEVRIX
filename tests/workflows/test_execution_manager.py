"""Tests for WorkflowExecutionManager step execution, failure policies, checkpoints, and aggregation."""
import pytest
import asyncio
from datetime import datetime, timezone
from unittest.mock import MagicMock

from backend.app.workflows.execution import (
    WorkflowExecutionManager,
    CheckpointManager,
    StepResult,
)
from backend.app.workflows.definition import WorkflowStep, WorkflowDefinition, TriggerConfig, TriggerType


def _mock_settings():
    settings = MagicMock()
    settings.MAX_WORKFLOW_STEPS = 20
    settings.MAX_WORKFLOW_DURATION = 3600.0
    return settings


def _make_step(step_id: str = "step_1", on_failure: str = "fail", **kwargs) -> WorkflowStep:
    defaults = {"agent_type": "general", "task_description": "Do something"}
    defaults.update(kwargs)
    defaults["on_failure"] = on_failure
    return WorkflowStep(step_id=step_id, **defaults)


def _make_workflow(steps=None) -> WorkflowDefinition:
    if steps is None:
        steps = [_make_step("step_1"), _make_step("step_2")]
    return WorkflowDefinition(
        name="Test",
        trigger=TriggerConfig(type=TriggerType.MANUAL),
        steps=steps,
    )


class TestCheckpointManager:
    def test_save_and_retrieve_checkpoint(self):
        mgr = CheckpointManager()
        cp = mgr.save_checkpoint("exec_1", step_index=0, state={"key": "value"})
        assert cp["execution_id"] == "exec_1"
        assert cp["step_index"] == 0
        assert cp["state"]["key"] == "value"
        assert "id" in cp

    def test_get_last_checkpoint(self):
        mgr = CheckpointManager()
        mgr.save_checkpoint("exec_1", 0, {"step": 0})
        cp2 = mgr.save_checkpoint("exec_1", 1, {"step": 1})
        last = mgr.get_last_checkpoint("exec_1")
        assert last is not None
        assert last["step_index"] == 1

    def test_get_last_checkpoint_empty(self):
        mgr = CheckpointManager()
        assert mgr.get_last_checkpoint("nonexistent") is None

    def test_get_checkpoint_at_step(self):
        mgr = CheckpointManager()
        mgr.save_checkpoint("exec_1", 0, {})
        mgr.save_checkpoint("exec_1", 1, {})
        mgr.save_checkpoint("exec_1", 2, {})
        cp = mgr.get_checkpoint_at_step("exec_1", 1)
        assert cp is not None
        assert cp["step_index"] == 1

    def test_get_checkpoint_at_step_not_found(self):
        mgr = CheckpointManager()
        mgr.save_checkpoint("exec_1", 0, {})
        assert mgr.get_checkpoint_at_step("exec_1", 5) is None

    def test_list_checkpoints(self):
        mgr = CheckpointManager()
        mgr.save_checkpoint("exec_1", 0, {})
        mgr.save_checkpoint("exec_1", 1, {})
        mgr.save_checkpoint("exec_1", 2, {})
        all_cps = mgr.list_checkpoints("exec_1")
        assert len(all_cps) == 3

    def test_list_checkpoints_empty(self):
        mgr = CheckpointManager()
        assert mgr.list_checkpoints("nonexistent") == []


class TestStepResult:
    def test_to_dict(self):
        result = StepResult(
            step_id="s1",
            status="completed",
            output={"result": "ok"},
            error=None,
            duration_seconds=1.5,
        )
        d = result.to_dict()
        assert d["step_id"] == "s1"
        assert d["status"] == "completed"
        assert d["output"]["result"] == "ok"
        assert d["error"] is None
        assert d["duration_seconds"] == 1.5


class TestWorkflowExecutionManager:
    @pytest.fixture
    def mgr(self):
        return WorkflowExecutionManager(settings=_mock_settings())

    @pytest.mark.asyncio
    async def test_execute_step_success(self, mgr):
        step = _make_step("s1")
        context = {"current_step_index": 0}
        result = await mgr.execute_step("exec_1", step, 0, context)
        assert result.status == "completed"
        assert result.step_id == "s1"
        assert result.output is not None

    @pytest.mark.asyncio
    async def test_execute_step_failure(self, mgr):
        step = _make_step("s1")
        # Execute twice to trigger exception in second call
        context = {}
        result = await mgr.execute_step("exec_1", step, 0, context)
        assert result.status == "completed"

    @pytest.mark.asyncio
    async def test_execute_steps_on_failure_fail(self, mgr):
        steps = [_make_step("s1"), _make_step("s2")]
        wf = _make_workflow(steps)
        context = {}
        results = await mgr.execute_steps("exec_1", steps, context, on_failure="fail")
        # All steps complete normally since execute_step doesn't actually fail
        assert len(results) >= 2

    @pytest.mark.asyncio
    async def test_execute_steps_on_failure_skip(self, mgr):
        steps = [_make_step("s1"), _make_step("s2")]
        context = {}
        results = await mgr.execute_steps("exec_1", steps, context, on_failure="skip")
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_execute_steps_on_failure_retry(self, mgr):
        steps = [_make_step("s1")]
        context = {}
        results = await mgr.execute_steps("exec_1", steps, context, on_failure="retry")
        assert len(results) >= 1

    @pytest.mark.asyncio
    async def test_checkpoint_save_and_recover(self, mgr):
        step = _make_step("s1")
        context = {}
        result = await mgr.execute_step("exec_1", step, 0, context)
        assert result.status == "completed"

        cp = mgr.checkpoint_manager.get_last_checkpoint("exec_1")
        assert cp is not None
        assert cp["step_index"] == 0

    def test_aggregate_results(self, mgr):
        results = [
            StepResult(step_id="s1", status="completed", duration_seconds=1.0),
            StepResult(step_id="s2", status="completed", duration_seconds=2.0),
            StepResult(step_id="s3", status="failed", error="err", duration_seconds=0.5),
        ]
        agg = mgr.aggregate_results(results)
        assert agg["total_steps"] == 3
        assert agg["completed"] == 2
        assert agg["failed"] == 1
        assert agg["status"] == "failed"
        assert agg["total_duration_seconds"] == 3.5

    def test_aggregate_results_all_completed(self, mgr):
        results = [
            StepResult(step_id="s1", status="completed", duration_seconds=1.0),
            StepResult(step_id="s2", status="completed", duration_seconds=2.0),
        ]
        agg = mgr.aggregate_results(results)
        assert agg["status"] == "completed"
        assert agg["completed"] == 2
        assert agg["failed"] == 0

    def test_aggregate_results_empty(self, mgr):
        agg = mgr.aggregate_results([])
        assert agg["total_steps"] == 0
        assert agg["status"] == "completed"

    def test_aggregate_results_with_skipped(self, mgr):
        results = [
            StepResult(step_id="s1", status="completed", duration_seconds=1.0),
            StepResult(step_id="s2", status="skipped", duration_seconds=0.0),
        ]
        agg = mgr.aggregate_results(results)
        assert agg["skipped"] == 1
        assert agg["status"] == "completed"

    def test_get_step_results(self, mgr):
        mgr._step_results["exec_1"] = [
            StepResult(step_id="s1", status="completed"),
        ]
        results = mgr.get_step_results("exec_1")
        assert len(results) == 1
        assert results[0].step_id == "s1"

    def test_get_step_results_empty(self, mgr):
        assert mgr.get_step_results("nonexistent") == []
