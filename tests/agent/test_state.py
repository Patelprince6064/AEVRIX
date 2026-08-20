"""Unit tests for AgentTask, AgentState, and state serialization."""
import pytest
from datetime import datetime

from agent.core.action import Action, ActionType
from agent.core.observation import Observation, ObservationType
from agent.core.planner import Plan, PlanStep, StepStatus
from agent.core.state import AgentState
from agent.core.task import AgentTask, TaskStatus


def test_agent_task_lifecycle():
    task = AgentTask(user_goal="Calculate 10 + 20", conversation_id="conv-123")
    assert task.id is not None
    assert task.status == TaskStatus.PENDING
    assert task.user_goal == "Calculate 10 + 20"
    assert task.conversation_id == "conv-123"

    task.mark_completed()
    assert task.status == TaskStatus.COMPLETED
    assert task.completed_at is not None

    d = task.to_dict()
    assert d["status"] == "completed"
    assert d["user_goal"] == "Calculate 10 + 20"

    restored = AgentTask.from_dict(d)
    assert restored.id == task.id
    assert restored.status == TaskStatus.COMPLETED


def test_agent_state_transitions_and_observations():
    state = AgentState(
        task_id="task-01",
        conversation_id="conv-01",
        user_goal="Analyze data",
        max_iterations=10,
    )
    assert state.status == TaskStatus.PENDING
    assert state.iteration == 0

    state.advance_iteration()
    assert state.iteration == 1
    assert state.current_step == 1

    obs = Observation(
        step_number=1,
        type=ObservationType.TOOL_RESULT,
        tool_name="calculator",
        success=True,
        output="42",
    )
    state.add_observation(obs)
    assert len(state.observations) == 1
    assert len(state.tool_results) == 1
    assert state.tool_results[0]["output"] == "42"
    assert state.get_latest_observation() == obs

    state.update_status(TaskStatus.COMPLETED)
    assert state.is_terminal() is True

    # Test serialization
    state_dict = state.to_dict()
    assert state_dict["status"] == "completed"
    assert state_dict["iteration"] == 1

    loaded = AgentState.from_dict(state_dict)
    assert loaded.task_id == "task-01"
    assert loaded.status == TaskStatus.COMPLETED
    assert len(loaded.observations) == 1
