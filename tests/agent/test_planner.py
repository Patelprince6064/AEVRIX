"""Unit tests for Planner, Plan, and dynamic replanning."""
import pytest
from agent.core.observation import Observation, ObservationType
from agent.core.planner import Plan, PlanStep, Planner, StepStatus


def test_planner_complexity_assessment():
    planner = Planner()

    # Simple queries should NOT plan
    assert planner.should_plan("hello") is False
    assert planner.should_plan("hi") is False
    assert planner.should_plan("thanks") is False

    # Multi-step queries SHOULD plan
    assert planner.should_plan("Calculate 120 * 15, calculate 500 / 4, and tell me which result is larger") is True
    assert planner.should_plan("Calculate 1250 * 4. If the result is greater than 3000, calculate the difference") is True
    assert planner.should_plan("Compare 25 * 10 and 30 * 8") is True


def test_plan_creation_and_steps():
    planner = Planner()

    direct_plan = planner.create_direct_plan("What is 2 + 2?")
    assert direct_plan.is_complex is False
    assert len(direct_plan.steps) == 1

    multi_plan = planner.create_plan("Calculate 120 * 15 and 500 / 4 and compare them")
    assert multi_plan.is_complex is True
    assert len(multi_plan.steps) >= 3

    current = multi_plan.get_current_step()
    assert current is not None
    assert current.status == StepStatus.PENDING

    multi_plan.mark_step_completed(1, result="1800")
    assert multi_plan.get_step_by_id(1).status == StepStatus.COMPLETED


def test_dynamic_replanning_on_failure():
    planner = Planner()
    plan = planner.create_plan("Calculate 100 / 0 and report result")

    current_step = plan.get_current_step()
    current_step.mark_in_progress()

    failed_obs = Observation(
        step_number=1,
        type=ObservationType.ERROR,
        tool_name="calculator",
        success=False,
        error="Division by zero",
    )

    initial_step_count = len(plan.steps)
    updated_plan = planner.replan(plan, failed_obs, reason="Tool execution failed")

    assert current_step.status == StepStatus.FAILED
    assert len(updated_plan.steps) == initial_step_count + 1
    assert "Retry" in updated_plan.steps[1].description
