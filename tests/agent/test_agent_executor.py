"""Unit tests for AgentExecutor."""
import pytest
from agent.core.action import Action, ActionType
from agent.core.agent_executor import AgentExecutor
from agent.core.context import AgentContext
from agent.core.observation import ObservationType
from agent.core.state import AgentState
from agent.core.task import AgentTask
from agent.models.providers.mock_provider import MockProvider
from agent.tools.builtin import create_default_tool_registry
from agent.tools.executor import ToolExecutor


@pytest.mark.asyncio
async def test_agent_executor_tool_call():
    registry = create_default_tool_registry()
    tool_exec = ToolExecutor(registry)
    provider = MockProvider()

    task = AgentTask(user_goal="Calculate 50 + 25", conversation_id="conv-1")
    state = AgentState(task_id=task.id, conversation_id="conv-1", user_goal=task.user_goal)
    ctx = AgentContext(
        task=task,
        state=state,
        registry=registry,
        executor=tool_exec,
        provider=provider,
    )

    executor = AgentExecutor()
    action = Action(
        type=ActionType.TOOL_CALL,
        tool_name="calculator",
        arguments={"expression": "50 + 25"},
    )

    observation = await executor.execute_action(action, step_number=1, context=ctx)
    assert observation.type == ObservationType.TOOL_RESULT
    assert observation.success is True
    assert "75" in str(observation.output)


@pytest.mark.asyncio
async def test_agent_executor_unregistered_tool():
    registry = create_default_tool_registry()
    tool_exec = ToolExecutor(registry)
    provider = MockProvider()

    task = AgentTask(user_goal="Run unknown", conversation_id="conv-1")
    state = AgentState(task_id=task.id, conversation_id="conv-1", user_goal=task.user_goal)
    ctx = AgentContext(
        task=task,
        state=state,
        registry=registry,
        executor=tool_exec,
        provider=provider,
    )

    executor = AgentExecutor()
    action = Action(
        type=ActionType.TOOL_CALL,
        tool_name="nonexistent_tool",
        arguments={},
    )

    obs = await executor.execute_action(action, step_number=1, context=ctx)
    assert obs.success is False
    assert "not registered" in obs.error
