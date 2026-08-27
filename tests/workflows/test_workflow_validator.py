"""Tests for WorkflowValidator definition and transition validation."""
import pytest
from unittest.mock import MagicMock

from backend.app.workflows.validator import WorkflowValidator
from backend.app.workflows.definition import (
    WorkflowDefinition,
    WorkflowStatus,
    TriggerConfig,
    TriggerType,
    ScheduleFrequency,
    WorkflowStep,
    ConditionConfig,
    WorkflowPermissions,
    WORKFLOW_TRANSITIONS,
)


def _mock_settings():
    settings = MagicMock()
    settings.MAX_WORKFLOW_STEPS = 20
    settings.MAX_WORKFLOW_DURATION = 3600.0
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


class TestWorkflowValidator:
    @pytest.fixture
    def validator(self):
        return WorkflowValidator(settings=_mock_settings())

    def test_valid_workflow_passes(self, validator):
        wf = _make_valid_workflow()
        errors = validator.validate_definition(wf)
        assert errors == []

    def test_empty_name_fails(self, validator):
        wf = _make_valid_workflow(name="")
        errors = validator.validate_definition(wf)
        assert any("name" in e.lower() for e in errors)

    def test_whitespace_name_fails(self, validator):
        wf = _make_valid_workflow(name="   ")
        errors = validator.validate_definition(wf)
        assert any("name" in e.lower() for e in errors)

    def test_long_name_fails(self, validator):
        wf = _make_valid_workflow(name="x" * 201)
        errors = validator.validate_definition(wf)
        assert any("200" in e for e in errors)

    def test_no_steps_fails(self, validator):
        wf = _make_valid_workflow(steps=[])
        errors = validator.validate_definition(wf)
        assert any("step" in e.lower() for e in errors)

    def test_too_many_steps_fails(self, validator):
        steps = [_make_step(f"step_{i}") for i in range(25)]
        wf = _make_valid_workflow(steps=steps)
        errors = validator.validate_definition(wf)
        assert any("more than" in e.lower() for e in errors)

    def test_duplicate_step_ids_fails(self, validator):
        steps = [_make_step("dup"), _make_step("dup")]
        wf = _make_valid_workflow(steps=steps)
        errors = validator.validate_definition(wf)
        assert any("duplicate" in e.lower() for e in errors)

    def test_step_missing_agent_type_fails(self, validator):
        step = WorkflowStep(step_id="s1", agent_type="", task_description="task")
        wf = _make_valid_workflow(steps=[step])
        errors = validator.validate_definition(wf)
        assert any("agent_type" in e for e in errors)

    def test_step_missing_task_description_fails(self, validator):
        step = WorkflowStep(step_id="s1", agent_type="general", task_description="")
        wf = _make_valid_workflow(steps=[step])
        errors = validator.validate_definition(wf)
        assert any("task_description" in e for e in errors)

    def test_step_negative_timeout_fails(self, validator):
        step = _make_step("s1", timeout_seconds=-5)
        wf = _make_valid_workflow(steps=[step])
        errors = validator.validate_definition(wf)
        assert any("timeout" in e.lower() for e in errors)

    def test_invalid_trigger_fails(self, validator):
        trigger = TriggerConfig(type=TriggerType.SCHEDULE, schedule_frequency=None, schedule_time=None)
        wf = _make_valid_workflow(trigger=trigger)
        errors = validator.validate_definition(wf)
        assert any("frequency" in e.lower() for e in errors)

    def test_condition_trigger_needs_conditions(self, validator):
        trigger = TriggerConfig(type=TriggerType.CONDITION)
        wf = _make_valid_workflow(trigger=trigger, conditions=[])
        errors = validator.validate_definition(wf)
        assert any("condition" in e.lower() for e in errors)

    def test_negative_max_retries_fails(self, validator):
        wf = _make_valid_workflow()
        wf.max_retries = -1
        errors = validator.validate_definition(wf)
        assert any("max_retries" in e.lower() for e in errors)

    def test_zero_timeout_fails(self, validator):
        wf = _make_valid_workflow()
        wf.timeout_seconds = 0
        errors = validator.validate_definition(wf)
        assert any("timeout" in e.lower() for e in errors)

    def test_negative_model_calls_fails(self, validator):
        wf = _make_valid_workflow()
        wf.permissions = WorkflowPermissions(max_model_calls=0)
        errors = validator.validate_definition(wf)
        assert any("model_calls" in e.lower() for e in errors)

    def test_negative_tool_calls_fails(self, validator):
        wf = _make_valid_workflow()
        wf.permissions = WorkflowPermissions(max_tool_calls=-1)
        errors = validator.validate_definition(wf)
        assert any("tool_calls" in e.lower() for e in errors)

    def test_negative_debounce_fails(self, validator):
        cond = ConditionConfig(condition_type="equals", target="t", value="v", debounce_minutes=-1)
        wf = _make_valid_workflow(
            trigger=TriggerConfig(type=TriggerType.CONDITION),
            conditions=[cond],
        )
        errors = validator.validate_definition(wf)
        assert any("debounce" in e.lower() for e in errors)

    def test_valid_transition(self, validator):
        assert validator.validate_transition("draft", "active") is True
        assert validator.validate_transition("active", "paused") is True
        assert validator.validate_transition("running", "completed") is True

    def test_invalid_transition(self, validator):
        assert validator.validate_transition("draft", "running") is False
        assert validator.validate_transition("completed", "running") is False
        assert validator.validate_transition("disabled", "active") is False

    def test_get_allowed_transitions(self, validator):
        allowed = validator.get_allowed_transitions("draft")
        assert "active" in allowed
        assert "running" not in allowed

    def test_validate_workflow_for_activation(self, validator):
        wf = _make_valid_workflow()
        errors = validator.validate_workflow_for_activation(wf)
        assert errors == []

    def test_validate_workflow_for_activation_timeout_exceeded(self, validator):
        wf = _make_valid_workflow()
        wf.timeout_seconds = 999999.0
        errors = validator.validate_workflow_for_activation(wf)
        assert any("timeout" in e.lower() for e in errors)
