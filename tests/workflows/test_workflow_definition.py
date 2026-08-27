"""Tests for WorkflowDefinition validation and status transitions."""
import pytest
from datetime import datetime, timezone

from backend.app.workflows.definition import (
    WorkflowDefinition,
    WorkflowStatus,
    TriggerConfig,
    TriggerType,
    ScheduleFrequency,
    WorkflowStep,
    WorkflowPermissions,
    ConditionConfig,
    WORKFLOW_TRANSITIONS,
)


def _make_step(step_id: str = "step_1", agent_type: str = "general", **kwargs) -> WorkflowStep:
    return WorkflowStep(step_id=step_id, agent_type=agent_type, task_description=f"Task {step_id}", **kwargs)


def _make_valid_workflow(name: str = "Test Workflow", steps=None) -> WorkflowDefinition:
    if steps is None:
        steps = [_make_step("step_1"), _make_step("step_2")]
    return WorkflowDefinition(
        name=name,
        description="A test workflow",
        trigger=TriggerConfig(type=TriggerType.MANUAL),
        steps=steps,
    )


class TestWorkflowDefinition:
    def test_workflow_valid_creation(self):
        wf = _make_valid_workflow()
        errors = wf.validate()
        assert errors == []

    def test_workflow_empty_name_fails(self):
        wf = _make_valid_workflow(name="")
        errors = wf.validate()
        assert any("name" in e.lower() for e in errors)

    def test_workflow_no_steps_fails(self):
        wf = _make_valid_workflow(steps=[])
        errors = wf.validate()
        assert any("step" in e.lower() for e in errors)

    def test_workflow_duplicate_step_ids_fails(self):
        steps = [_make_step("dup"), _make_step("dup")]
        wf = _make_valid_workflow(steps=steps)
        errors = wf.validate()
        assert any("duplicate" in e.lower() for e in errors)

    def test_workflow_excessive_steps_fails(self):
        steps = [_make_step(f"step_{i}") for i in range(21)]
        wf = _make_valid_workflow(steps=steps)
        errors = wf.validate()
        assert any("exceed" in e.lower() or "20" in e for e in errors)

    def test_workflow_valid_status_transitions(self):
        valid_transitions = [
            ("draft", "active"),
            ("draft", "disabled"),
            ("draft", "cancelled"),
            ("active", "paused"),
            ("active", "running"),
            ("active", "cancelled"),
            ("paused", "active"),
            ("paused", "cancelled"),
            ("running", "completed"),
            ("running", "failed"),
            ("running", "cancelled"),
            ("completed", "active"),
            ("completed", "draft"),
            ("failed", "active"),
            ("failed", "draft"),
            ("cancelled", "draft"),
            ("cancelled", "active"),
            ("disabled", "draft"),
        ]
        for current, target in valid_transitions:
            assert target in WORKFLOW_TRANSITIONS.get(current, []), (
                f"Transition {current} -> {target} should be valid"
            )

    def test_workflow_invalid_status_transition(self):
        invalid = [
            ("draft", "running"),
            ("draft", "completed"),
            ("draft", "waiting"),
            ("completed", "running"),
            ("disabled", "active"),
        ]
        for current, target in invalid:
            assert target not in WORKFLOW_TRANSITIONS.get(current, []), (
                f"Transition {current} -> {target} should be invalid"
            )

    def test_workflow_to_dict_and_from_dict(self):
        wf = _make_valid_workflow()
        wf.created_at = datetime(2026, 1, 15, tzinfo=timezone.utc)
        wf.updated_at = datetime(2026, 1, 16, tzinfo=timezone.utc)

        d = wf.to_dict()
        restored = WorkflowDefinition.from_dict(d)

        assert restored.id == wf.id
        assert restored.name == wf.name
        assert restored.description == wf.description
        assert len(restored.steps) == len(wf.steps)
        assert restored.trigger.type == wf.trigger.type
        assert restored.created_at == wf.created_at
        assert restored.updated_at == wf.updated_at

    def test_workflow_has_external_side_effects(self):
        step_with_approval = _make_step("s1", requires_approval=True)
        wf = _make_valid_workflow(steps=[step_with_approval])
        assert wf.has_external_side_effects() is True

    def test_workflow_no_external_side_effects(self):
        wf = _make_valid_workflow()
        assert wf.has_external_side_effects() is False

    def test_workflow_get_step(self):
        s1 = _make_step("alpha")
        s2 = _make_step("beta")
        wf = _make_valid_workflow(steps=[s1, s2])

        found = wf.get_step("beta")
        assert found is not None
        assert found.step_id == "beta"

        missing = wf.get_step("nonexistent")
        assert missing is None

    def test_workflow_trigger_config_roundtrip(self):
        tc = TriggerConfig(
            type=TriggerType.SCHEDULE,
            schedule_frequency=ScheduleFrequency.DAILY,
            schedule_time="09:00",
            timezone="US/Eastern",
            max_executions=10,
        )
        d = tc.to_dict()
        restored = TriggerConfig.from_dict(d)
        assert restored.type == TriggerType.SCHEDULE
        assert restored.schedule_frequency == ScheduleFrequency.DAILY
        assert restored.schedule_time == "09:00"
        assert restored.timezone == "US/Eastern"
        assert restored.max_executions == 10

    def test_workflow_condition_config_roundtrip(self):
        cc = ConditionConfig(
            condition_type="equals",
            target="cpu_usage",
            value=90,
            debounce_minutes=15,
        )
        d = cc.to_dict()
        restored = ConditionConfig.from_dict(d)
        assert restored.condition_type == "equals"
        assert restored.target == "cpu_usage"
        assert restored.value == 90
        assert restored.debounce_minutes == 15

    def test_workflow_permissions_roundtrip(self):
        perms = WorkflowPermissions(
            allowed_tools=["web_search", "python_execute"],
            denied_tools=["file_delete"],
            max_model_calls=100,
        )
        d = perms.to_dict()
        restored = WorkflowPermissions.from_dict(d)
        assert restored.allowed_tools == ["web_search", "python_execute"]
        assert restored.max_model_calls == 100

    def test_workflow_status_enum_values(self):
        assert WorkflowStatus.DRAFT.value == "draft"
        assert WorkflowStatus.ACTIVE.value == "active"
        assert WorkflowStatus.RUNNING.value == "running"
        assert WorkflowStatus.COMPLETED.value == "completed"
        assert WorkflowStatus.FAILED.value == "failed"
        assert WorkflowStatus.CANCELLED.value == "cancelled"

    def test_workflow_negative_max_retries_fails(self):
        wf = _make_valid_workflow()
        wf.max_retries = -1
        errors = wf.validate()
        assert any("max_retries" in e.lower() for e in errors)

    def test_workflow_zero_timeout_fails(self):
        wf = _make_valid_workflow()
        wf.timeout_seconds = 0
        errors = wf.validate()
        assert any("timeout" in e.lower() for e in errors)
