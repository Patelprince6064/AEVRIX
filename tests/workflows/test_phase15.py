"""Comprehensive Phase 15 tests for Workflow Engine & DAG execution."""
import pytest
import asyncio
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.workflows.definition import (
    WorkflowDefinition, WorkflowStatus, ExecutionStatus, StepStatus,
    TriggerConfig, TriggerType, ConditionConfig, WorkflowStep,
    WorkflowPermissions, RetryPolicy, FailurePolicy, StepType,
)
from backend.app.workflows.dag import DAGValidator, DAGExecutor, DAGValidationError
from backend.app.workflows.execution import (
    WorkflowExecutionManager, WorkflowContext, StepResult,
    CheckpointManager, _resolve_template, _resolve_mapping,
)
from backend.app.workflows.engine import WorkflowEngine
from backend.app.workflows.templates import WorkflowTemplates
from backend.app.workflows.validator import WorkflowValidator


def _mock_settings():
    settings = MagicMock()
    settings.MAX_WORKFLOW_STEPS = 20
    settings.MAX_WORKFLOW_DURATION = 3600.0
    settings.MAX_WORKFLOW_RETRIES = 3
    settings.SCHEDULER_POLL_INTERVAL = 30.0
    settings.MISSED_SCHEDULE_POLICY = "skip"
    settings.WORKFLOW_HEARTBEAT_TIMEOUT = 120.0
    settings.MAX_CONDITION_CHECKS_PER_HOUR = 60
    settings.MAX_PARALLEL_SUBTASKS = 5
    return settings


def _make_step(step_id: str, **kwargs) -> WorkflowStep:
    defaults = {"step_id": step_id, "step_type": StepType.AGENT, "agent_type": "general", "task_description": f"Task {step_id}"}
    defaults.update(kwargs)
    return WorkflowStep(**defaults)


def _make_valid_workflow(**kwargs) -> WorkflowDefinition:
    defaults = {
        "name": "Test Workflow",
        "description": "A test workflow",
        "user_id": "test_user",
        "trigger": TriggerConfig(type=TriggerType.MANUAL),
        "steps": [_make_step("step_1")],
    }
    defaults.update(kwargs)
    return WorkflowDefinition(**defaults)


# ============================================================
# 1. Workflow Creation Tests
# ============================================================

class TestWorkflowCreation:
    @pytest.fixture
    def engine(self):
        eng = WorkflowEngine(settings=_mock_settings())
        eng.state_manager.save_workflow = AsyncMock()
        eng.state_manager.get_workflow = AsyncMock(return_value=None)
        eng.state_manager.delete_workflow = AsyncMock(return_value=True)
        eng.state_manager.save_execution = AsyncMock()
        eng.state_manager.get_execution = AsyncMock(return_value=None)
        eng.state_manager.list_executions = AsyncMock(return_value=[])
        eng.state_manager.save_audit_log = AsyncMock()
        eng.state_manager.save_notification = AsyncMock()
        return eng

    @pytest.mark.asyncio
    async def test_create_workflow(self, engine):
        wf = _make_valid_workflow()
        result = await engine.create_workflow(wf, user_id="test_user")
        assert result.name == "Test Workflow"
        assert result.version == 1
        assert result.user_id == "test_user"
        assert result.status == WorkflowStatus.DRAFT
        engine.state_manager.save_workflow.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_create_workflow_validation_error(self, engine):
        wf = _make_valid_workflow(name="")
        with pytest.raises(ValueError, match="validation failed"):
            await engine.create_workflow(wf, user_id="test_user")

    @pytest.mark.asyncio
    async def test_create_workflow_with_dependencies(self, engine):
        steps = [
            _make_step("step_1"),
            _make_step("step_2", dependencies=["step_1"]),
            _make_step("step_3", dependencies=["step_2"]),
        ]
        wf = _make_valid_workflow(steps=steps)
        result = await engine.create_workflow(wf, user_id="test_user")
        assert len(result.steps) == 3
        assert result.steps[1].dependencies == ["step_1"]
        assert result.steps[2].dependencies == ["step_2"]

    @pytest.mark.asyncio
    async def test_create_workflow_with_retry_policy(self, engine):
        steps = [
            _make_step("step_1", retry_policy=RetryPolicy(max_retries=5, retry_delay=2.0)),
        ]
        wf = _make_valid_workflow(steps=steps)
        result = await engine.create_workflow(wf, user_id="test_user")
        assert result.steps[0].retry_policy.max_retries == 5
        assert result.steps[0].retry_policy.retry_delay == 2.0


# ============================================================
# 2. Workflow Validation Tests
# ============================================================

class TestWorkflowValidation:
    def test_valid_workflow(self):
        wf = _make_valid_workflow()
        errors = wf.validate()
        assert len(errors) == 0

    def test_empty_name(self):
        wf = _make_valid_workflow(name="")
        errors = wf.validate()
        assert any("name" in e.lower() for e in errors)

    def test_no_steps(self):
        wf = _make_valid_workflow(steps=[])
        errors = wf.validate()
        assert any("step" in e.lower() for e in errors)

    def test_duplicate_step_ids(self):
        steps = [_make_step("s1"), _make_step("s1")]
        wf = _make_valid_workflow(steps=steps)
        errors = wf.validate()
        assert any("duplicate" in e.lower() for e in errors)

    def test_missing_dependency(self):
        steps = [_make_step("s1", dependencies=["s_nonexistent"])]
        wf = _make_valid_workflow(steps=steps)
        errors = wf.validate()
        assert any("unknown step" in e.lower() for e in errors)


# ============================================================
# 3. DAG Validation Tests
# ============================================================

class TestDAGValidation:
    def setup_method(self):
        self.validator = DAGValidator(max_depth=50)

    def test_valid_dag(self):
        steps = [
            _make_step("a"),
            _make_step("b", dependencies=["a"]),
            _make_step("c", dependencies=["b"]),
        ]
        wf = _make_valid_workflow(steps=steps)
        errors = self.validator.validate(wf)
        assert len(errors) == 0

    def test_cycle_detection_simple(self):
        steps = [
            _make_step("a", dependencies=["c"]),
            _make_step("b", dependencies=["a"]),
            _make_step("c", dependencies=["b"]),
        ]
        wf = _make_valid_workflow(steps=steps)
        errors = self.validator.validate(wf)
        assert any("cycle" in e.lower() for e in errors)

    def test_self_dependency(self):
        steps = [_make_step("a", dependencies=["a"])]
        wf = _make_valid_workflow(steps=steps)
        errors = self.validator.validate(wf)
        assert any("itself" in e.lower() for e in errors)

    def test_missing_dependency(self):
        steps = [_make_step("a", dependencies=["ghost"])]
        wf = _make_valid_workflow(steps=steps)
        errors = self.validator.validate(wf)
        assert any("non-existent" in e.lower() for e in errors)

    def test_duplicate_ids(self):
        steps = [_make_step("x"), _make_step("x")]
        wf = _make_valid_workflow(steps=steps)
        errors = self.validator.validate(wf)
        assert any("duplicate" in e.lower() for e in errors)

    def test_parallel_independent_steps(self):
        steps = [
            _make_step("a"),
            _make_step("b"),
            _make_step("c", dependencies=["a", "b"]),
        ]
        wf = _make_valid_workflow(steps=steps)
        errors = self.validator.validate(wf)
        assert len(errors) == 0


# ============================================================
# 4. DAG Execution Tests
# ============================================================

class TestDAGExecution:
    def setup_method(self):
        self.dag = DAGExecutor()

    def test_linear_dag(self):
        steps = [_make_step("a"), _make_step("b", dependencies=["a"]), _make_step("c", dependencies=["b"])]
        self.dag.initialize(steps)
        ready = self.dag.get_ready_steps()
        assert ready == ["a"]
        self.dag.mark_completed("a")
        ready = self.dag.get_ready_steps()
        assert ready == ["b"]
        self.dag.mark_completed("b")
        ready = self.dag.get_ready_steps()
        assert ready == ["c"]
        self.dag.mark_completed("c")
        assert self.dag.is_complete()

    def test_parallel_dag(self):
        steps = [_make_step("a"), _make_step("b"), _make_step("c", dependencies=["a", "b"])]
        self.dag.initialize(steps)
        ready = self.dag.get_ready_steps()
        assert set(ready) == {"a", "b"}
        self.dag.mark_completed("a")
        ready = self.dag.get_ready_steps()
        assert "b" in ready
        assert "c" not in ready
        self.dag.mark_completed("b")
        ready = self.dag.get_ready_steps()
        assert "c" in ready

    def test_failure_blocks_dependents(self):
        steps = [_make_step("a"), _make_step("b", dependencies=["a"]), _make_step("c", dependencies=["b"])]
        self.dag.initialize(steps)
        self.dag.mark_completed("a")
        blocked = self.dag.mark_failed("b")
        assert "c" in blocked
        assert self.dag.is_complete()

    def test_execution_levels(self):
        steps = [
            _make_step("a"), _make_step("b"),
            _make_step("c", dependencies=["a"]),
            _make_step("d", dependencies=["b"]),
            _make_step("e", dependencies=["c", "d"]),
        ]
        self.dag.initialize(steps)
        levels = self.dag.get_execution_levels()
        assert len(levels) == 3
        assert set(levels[0]) == {"a", "b"}
        assert set(levels[1]) == {"c", "d"}
        assert set(levels[2]) == {"e"}


# ============================================================
# 5. Execution Order Tests
# ============================================================

class TestExecutionOrder:
    def test_sequential_order(self):
        steps = [_make_step("a"), _make_step("b", dependencies=["a"]), _make_step("c", dependencies=["b"])]
        wf = _make_valid_workflow(steps=steps)
        order = wf.get_execution_order()
        assert len(order) == 3
        assert order[0] == ["a"]
        assert order[1] == ["b"]
        assert order[2] == ["c"]

    def test_parallel_order(self):
        steps = [_make_step("a"), _make_step("b"), _make_step("c", dependencies=["a", "b"])]
        wf = _make_valid_workflow(steps=steps)
        order = wf.get_execution_order()
        assert len(order) == 2
        assert set(order[0]) == {"a", "b"}
        assert order[1] == ["c"]

    def test_diamond_dag(self):
        steps = [
            _make_step("a"),
            _make_step("b", dependencies=["a"]),
            _make_step("c", dependencies=["a"]),
            _make_step("d", dependencies=["b", "c"]),
        ]
        wf = _make_valid_workflow(steps=steps)
        order = wf.get_execution_order()
        assert len(order) == 3
        assert order[0] == ["a"]
        assert set(order[1]) == {"b", "c"}
        assert order[2] == ["d"]


# ============================================================
# 6. Template Resolution Tests
# ============================================================

class TestTemplateResolution:
    def test_simple_variable(self):
        result = _resolve_template("Hello {{input.name}}", {"input": {"name": "World"}})
        assert result == "Hello World"

    def test_nested_variable(self):
        result = _resolve_template("{{step.research.result}}", {"step": {"research": {"result": "data"}}})
        assert result == "data"

    def test_unresolved_variable(self):
        result = _resolve_template("{{input.missing}}", {"input": {}})
        assert result == "{{input.missing}}"

    def test_no_template(self):
        result = _resolve_template("plain text", {})
        assert result == "plain text"

    def test_json_variable(self):
        result = _resolve_template("{{input.data}}", {"input": {"data": {"key": "val"}}})
        assert '"key": "val"' in result

    def test_disallowed_prefix(self):
        result = _resolve_template("{{system.secret}}", {"system": {"secret": "nope"}})
        assert result == "{{system.secret}}"

    def test_mapping_resolution(self):
        mapping = {"topic": "{{input.topic}}", "result": "{{step.s1.result}}"}
        ctx = {"input": {"topic": "AI"}, "step": {"s1": {"result": "found"}}}
        resolved = _resolve_mapping(mapping, ctx)
        assert resolved == {"topic": "AI", "result": "found"}


# ============================================================
# 7. Checkpoint Manager Tests
# ============================================================

class TestCheckpointManager:
    def test_save_and_retrieve(self):
        cm = CheckpointManager()
        cm.save_checkpoint("exec_1", 0, {"completed_step": "a"})
        cm.save_checkpoint("exec_1", 1, {"completed_step": "b"})
        last = cm.get_last_checkpoint("exec_1")
        assert last["state"]["completed_step"] == "b"

    def test_get_completed_steps(self):
        cm = CheckpointManager()
        cm.save_checkpoint("exec_1", 0, {"completed_step": "a"})
        cm.save_checkpoint("exec_1", 1, {"completed_step": "b"})
        completed = cm.get_completed_steps("exec_1")
        assert completed == {"a", "b"}

    def test_empty_checkpoints(self):
        cm = CheckpointManager()
        assert cm.get_last_checkpoint("nonexistent") is None
        assert cm.list_checkpoints("nonexistent") == []


# ============================================================
# 8. WorkflowContext Tests
# ============================================================

class TestWorkflowContext:
    def test_context_creation(self):
        ctx = WorkflowContext("wf_1", "exec_1", "user_1", {"topic": "AI"})
        assert ctx.workflow_id == "wf_1"
        assert ctx.execution_id == "exec_1"
        assert ctx.user_id == "user_1"
        assert ctx.input == {"topic": "AI"}

    def test_context_to_dict(self):
        ctx = WorkflowContext("wf_1", "exec_1", "user_1")
        d = ctx.to_dict()
        assert d["workflow_id"] == "wf_1"
        assert d["status"] == ExecutionStatus.RUNNING.value


# ============================================================
# 9. Workflow Engine CRUD Tests
# ============================================================

class TestWorkflowEngineCRUD:
    @pytest.fixture
    def engine(self):
        eng = WorkflowEngine(settings=_mock_settings())
        eng.state_manager.save_workflow = AsyncMock()
        eng.state_manager.get_workflow = AsyncMock(return_value=None)
        eng.state_manager.delete_workflow = AsyncMock(return_value=True)
        eng.state_manager.save_execution = AsyncMock()
        eng.state_manager.get_execution = AsyncMock(return_value=None)
        eng.state_manager.list_executions = AsyncMock(return_value=[])
        eng.state_manager.save_audit_log = AsyncMock()
        eng.state_manager.save_notification = AsyncMock()
        return eng

    @pytest.mark.asyncio
    async def test_create_and_get(self, engine):
        wf = _make_valid_workflow()
        await engine.create_workflow(wf, user_id="u1")
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)
        result = await engine.get_workflow(wf.id)
        assert result is not None

    @pytest.mark.asyncio
    async def test_update_workflow(self, engine):
        existing = _make_valid_workflow()
        existing.status = WorkflowStatus.DRAFT
        existing.version = 1
        engine.state_manager.get_workflow = AsyncMock(return_value=existing)
        updated = _make_valid_workflow(name="Updated")
        result = await engine.update_workflow(existing.id, updated, user_id="u1")
        assert result.version == 2
        assert result.name == "Updated"

    @pytest.mark.asyncio
    async def test_update_running_fails(self, engine):
        existing = _make_valid_workflow()
        existing.status = WorkflowStatus.RUNNING
        engine.state_manager.get_workflow = AsyncMock(return_value=existing)
        with pytest.raises(ValueError, match="currently running"):
            await engine.update_workflow(existing.id, _make_valid_workflow(), user_id="u1")

    @pytest.mark.asyncio
    async def test_delete_workflow(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.DRAFT
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)
        result = await engine.delete_workflow(wf.id, user_id="u1")
        assert result is True

    @pytest.mark.asyncio
    async def test_delete_not_found(self, engine):
        with pytest.raises(ValueError, match="not found"):
            await engine.delete_workflow("nonexistent", user_id="u1")


# ============================================================
# 10. State Transition Tests
# ============================================================

class TestStateTransitions:
    @pytest.fixture
    def engine(self):
        eng = WorkflowEngine(settings=_mock_settings())
        eng.state_manager.save_workflow = AsyncMock()
        eng.state_manager.get_workflow = AsyncMock(return_value=None)
        eng.state_manager.save_audit_log = AsyncMock()
        return eng

    @pytest.mark.asyncio
    async def test_activate_from_draft(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.DRAFT
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)
        result = await engine.activate_workflow(wf.id, user_id="u1")
        assert result.status == WorkflowStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_pause_from_active(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.ACTIVE
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)
        result = await engine.pause_workflow(wf.id, user_id="u1")
        assert result.status == WorkflowStatus.PAUSED

    @pytest.mark.asyncio
    async def test_resume_from_paused(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.PAUSED
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)
        result = await engine.resume_workflow(wf.id, user_id="u1")
        assert result.status == WorkflowStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_cancel_from_active(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.ACTIVE
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)
        result = await engine.cancel_workflow(wf.id, user_id="u1")
        assert result.status == WorkflowStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_invalid_transition(self, engine):
        wf = _make_valid_workflow()
        wf.status = WorkflowStatus.COMPLETED
        engine.state_manager.get_workflow = AsyncMock(return_value=wf)
        with pytest.raises(ValueError, match="Cannot transition"):
            await engine.pause_workflow(wf.id, user_id="u1")


# ============================================================
# 11. Workflow Templates Tests
# ============================================================

class TestWorkflowTemplates:
    def test_list_templates(self):
        templates = WorkflowTemplates.list_templates()
        assert len(templates) >= 4
        ids = [t["id"] for t in templates]
        assert "ai_research" in ids
        assert "code_development" in ids
        assert "document_analysis" in ids
        assert "multi_agent" in ids

    def test_create_research_template(self):
        wf = WorkflowTemplates.create_from_template("ai_research", "user_1", {"topic": "AI agents"})
        assert wf is not None
        assert wf.name == "AI Research Workflow"
        assert len(wf.steps) == 4
        assert wf.user_id == "user_1"
        step_ids = [s.step_id for s in wf.steps]
        assert "research" in step_ids
        assert "analyze" in step_ids
        assert "verify" in step_ids
        assert "report" in step_ids

    def test_create_coding_template(self):
        wf = WorkflowTemplates.create_from_template("code_development", "user_1")
        assert wf is not None
        assert len(wf.steps) == 4
        step_types = [s.step_type for s in wf.steps]
        assert StepType.AGENT in step_types
        assert StepType.TOOL in step_types

    def test_create_document_template(self):
        wf = WorkflowTemplates.create_from_template("document_analysis", "user_1")
        assert wf is not None
        assert len(wf.steps) == 4

    def test_create_multi_agent_template(self):
        wf = WorkflowTemplates.create_from_template("multi_agent", "user_1")
        assert wf is not None
        assert len(wf.steps) == 7

    def test_unknown_template(self):
        wf = WorkflowTemplates.create_from_template("nonexistent", "user_1")
        assert wf is None


# ============================================================
# 12. Step Type Tests
# ============================================================

class TestStepTypes:
    def test_agent_step(self):
        step = _make_step("s1", step_type=StepType.AGENT, agent_type="research")
        assert step.step_type == StepType.AGENT
        assert step.agent_type == "research"

    def test_tool_step(self):
        step = _make_step("s1", step_type=StepType.TOOL, tool_name="web_search")
        assert step.step_type == StepType.TOOL
        assert step.tool_name == "web_search"

    def test_transform_step(self):
        step = _make_step("s1", step_type=StepType.TRANSFORM, transform_config={"type": "merge"})
        assert step.step_type == StepType.TRANSFORM
        assert step.transform_config["type"] == "merge"

    def test_condition_step(self):
        step = _make_step("s1", step_type=StepType.CONDITION, condition_config={"expression": "true"})
        assert step.step_type == StepType.CONDITION

    def test_verify_step(self):
        step = _make_step("s1", step_type=StepType.VERIFY)
        assert step.step_type == StepType.VERIFY

    def test_output_step(self):
        step = _make_step("s1", step_type=StepType.OUTPUT, output_config={"format": "json"})
        assert step.step_type == StepType.OUTPUT

    def test_wait_step(self):
        step = _make_step("s1", step_type=StepType.WAIT, wait_config={"duration_seconds": 5})
        assert step.step_type == StepType.WAIT

    def test_serialization_roundtrip(self):
        step = _make_step("s1", step_type=StepType.AGENT, retry_policy=RetryPolicy(max_retries=3), failure_policy=FailurePolicy.RETRY)
        d = step.to_dict()
        restored = WorkflowStep.from_dict(d)
        assert restored.step_type == StepType.AGENT
        assert restored.retry_policy.max_retries == 3
        assert restored.failure_policy == FailurePolicy.RETRY


# ============================================================
# 13. DAG Execution Manager Tests
# ============================================================

class TestDAGExecutionManager:
    @pytest.mark.asyncio
    async def test_execute_simple_dag(self):
        mgr = WorkflowExecutionManager(settings=_mock_settings())
        steps = [_make_step("a"), _make_step("b", dependencies=["a"])]
        wf = _make_valid_workflow(steps=steps)
        ctx = WorkflowContext(wf.id, "exec_1", "user_1")

        result = await mgr.execute_dag(wf, "exec_1", ctx)
        assert result["status"] == "completed"
        assert result["total_steps"] == 2
        assert result["completed"] == 2

    @pytest.mark.asyncio
    async def test_execute_parallel_dag(self):
        mgr = WorkflowExecutionManager(settings=_mock_settings())
        steps = [_make_step("a"), _make_step("b"), _make_step("c", dependencies=["a", "b"])]
        wf = _make_valid_workflow(steps=steps)
        ctx = WorkflowContext(wf.id, "exec_1", "user_1")

        result = await mgr.execute_dag(wf, "exec_1", ctx)
        assert result["status"] == "completed"
        assert result["completed"] == 3

    @pytest.mark.asyncio
    async def test_execute_with_condition_skip(self):
        mgr = WorkflowExecutionManager(settings=_mock_settings())
        steps = [
            _make_step("a"),
            _make_step("b", dependencies=["a"], condition="false"),
        ]
        wf = _make_valid_workflow(steps=steps)
        ctx = WorkflowContext(wf.id, "exec_1", "user_1")

        result = await mgr.execute_dag(wf, "exec_1", ctx)
        assert result["skipped"] >= 1


# ============================================================
# 14. Input/Output Mapping Tests
# ============================================================

class TestInputOutputMapping:
    @pytest.mark.asyncio
    async def test_input_mapping_resolution(self):
        mgr = WorkflowExecutionManager(settings=_mock_settings())
        step = _make_step("s1", input_mapping={"topic": "{{input.topic}}"})
        wf = _make_valid_workflow(steps=[step])
        ctx = WorkflowContext(wf.id, "exec_1", "user_1", {"topic": "AI Research"})

        result = await mgr.execute_dag(wf, "exec_1", ctx)
        assert result["status"] == "completed"


# ============================================================
# 15. Failure Policy Tests
# ============================================================

class TestFailurePolicies:
    def test_failure_policy_values(self):
        assert FailurePolicy.STOP.value == "stop"
        assert FailurePolicy.RETRY.value == "retry"
        assert FailurePolicy.CONTINUE.value == "continue"
        assert FailurePolicy.SKIP.value == "skip"
        assert FailurePolicy.REPLAN.value == "replan"

    def test_step_failure_policy(self):
        step = _make_step("s1", failure_policy=FailurePolicy.CONTINUE)
        assert step.failure_policy == FailurePolicy.CONTINUE


# ============================================================
# 16. Retry Policy Tests
# ============================================================

class TestRetryPolicy:
    def test_default_retry_policy(self):
        rp = RetryPolicy()
        assert rp.max_retries == 3
        assert rp.retry_delay == 1.0
        assert rp.backoff_multiplier == 2.0

    def test_custom_retry_policy(self):
        rp = RetryPolicy(max_retries=5, retry_delay=3.0, backoff_multiplier=3.0)
        assert rp.max_retries == 5
        assert rp.retry_delay == 3.0

    def test_serialization(self):
        rp = RetryPolicy(max_retries=2)
        d = rp.to_dict()
        restored = RetryPolicy.from_dict(d)
        assert restored.max_retries == 2

    def test_from_empty_dict(self):
        rp = RetryPolicy.from_dict({})
        assert rp.max_retries == 3


# ============================================================
# 17. User Isolation Tests
# ============================================================

class TestUserIsolation:
    def test_user_id_set_on_create(self):
        wf = _make_valid_workflow(user_id="user_a")
        assert wf.user_id == "user_a"

    def test_user_id_in_dict(self):
        wf = _make_valid_workflow(user_id="user_a")
        d = wf.to_dict()
        assert d["user_id"] == "user_a"


# ============================================================
# 18. Workflow Definition Serialization Tests
# ============================================================

class TestWorkflowSerialization:
    def test_to_dict_roundtrip(self):
        wf = _make_valid_workflow()
        d = wf.to_dict()
        restored = WorkflowDefinition.from_dict(d)
        assert restored.name == wf.name
        assert restored.user_id == wf.user_id
        assert len(restored.steps) == len(wf.steps)

    def test_step_serialization(self):
        step = _make_step("s1", dependencies=["s0"], retry_policy=RetryPolicy(max_retries=2))
        d = step.to_dict()
        restored = WorkflowStep.from_dict(d)
        assert restored.step_id == "s1"
        assert restored.dependencies == ["s0"]
        assert restored.retry_policy.max_retries == 2

    def test_permissions_serialization(self):
        perms = WorkflowPermissions(max_parallel_steps=10, max_execution_duration=7200.0)
        d = perms.to_dict()
        restored = WorkflowPermissions.from_dict(d)
        assert restored.max_parallel_steps == 10
        assert restored.max_execution_duration == 7200.0


# ============================================================
# 19. Complex Workflow Tests
# ============================================================

class TestComplexWorkflows:
    def test_diamond_dag(self):
        steps = [
            _make_step("start"),
            _make_step("left", dependencies=["start"]),
            _make_step("right", dependencies=["start"]),
            _make_step("end", dependencies=["left", "right"]),
        ]
        wf = _make_valid_workflow(steps=steps)
        errors = wf.validate()
        assert len(errors) == 0
        order = wf.get_execution_order()
        assert len(order) == 3

    def test_wide_parallel(self):
        steps = [_make_step(f"p{i}") for i in range(10)]
        steps.append(_make_step("final", dependencies=[f"p{i}" for i in range(10)]))
        wf = _make_valid_workflow(steps=steps)
        errors = wf.validate()
        assert len(errors) == 0

    def test_deep_chain(self):
        steps = [_make_step("s0")]
        for i in range(1, 15):
            steps.append(_make_step(f"s{i}", dependencies=[f"s{i-1}"]))
        wf = _make_valid_workflow(steps=steps)
        errors = wf.validate()
        assert len(errors) == 0
        order = wf.get_execution_order()
        assert len(order) == 15


# ============================================================
# 20. Basic Workflow Test (Calculator)
# ============================================================

class TestBasicWorkflow:
    @pytest.mark.asyncio
    async def test_calculator_workflow(self):
        mgr = WorkflowExecutionManager(settings=_mock_settings())

        calc_step = _make_step(
            "calculate",
            step_type=StepType.TOOL,
            tool_name="calculator",
            task_description="Calculate 125 * 48",
        )
        verify_step = _make_step(
            "verify",
            step_type=StepType.VERIFY,
            agent_type="verification",
            task_description="Verify the calculation result",
            dependencies=["calculate"],
        )
        steps = [calc_step, verify_step]
        wf = _make_valid_workflow(steps=steps)
        ctx = WorkflowContext(wf.id, "exec_1", "user_1")

        result = await mgr.execute_dag(wf, "exec_1", ctx)
        assert result["status"] == "completed"
        assert result["total_steps"] == 2
        assert "calculate" in result["steps"]
        assert "verify" in result["steps"]


# ============================================================
# 21. Event Emission Tests
# ============================================================

class TestEventEmission:
    @pytest.mark.asyncio
    async def test_event_callback(self):
        mgr = WorkflowExecutionManager(settings=_mock_settings())
        events = []

        async def on_event(event_type, data):
            events.append((event_type, data))

        mgr.register_event_callback("workflow_started", on_event)
        steps = [_make_step("a")]
        wf = _make_valid_workflow(steps=steps)
        ctx = WorkflowContext(wf.id, "exec_1", "user_1")

        await mgr.execute_dag(wf, "exec_1", ctx)
        assert len(events) >= 1
        assert events[0][0] == "workflow_started"


# ============================================================
# 22. Validator Tests
# ============================================================

class TestWorkflowValidator:
    def setup_method(self):
        self.validator = WorkflowValidator(_mock_settings())

    def test_valid_workflow(self):
        wf = _make_valid_workflow()
        errors = self.validator.validate_definition(wf)
        assert len(errors) == 0

    def test_empty_name(self):
        wf = _make_valid_workflow(name="")
        errors = self.validator.validate_definition(wf)
        assert any("name" in e.lower() for e in errors)

    def test_invalid_timeout(self):
        wf = _make_valid_workflow(timeout_seconds=-1)
        errors = self.validator.validate_definition(wf)
        assert any("timeout" in e.lower() for e in errors)

    def test_valid_transition(self):
        assert self.validator.validate_transition("draft", "active") is True
        assert self.validator.validate_transition("draft", "running") is False

    def test_allowed_transitions(self):
        transitions = self.validator.get_allowed_transitions("draft")
        assert "active" in transitions
        assert "running" not in transitions
