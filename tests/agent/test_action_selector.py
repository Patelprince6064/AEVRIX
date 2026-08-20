"""Unit tests for ActionSelector and Action parsing."""
import pytest
from agent.core.action import Action, ActionType
from agent.core.action_selector import ActionSelector
from agent.core.context import AgentConfig, AgentContext
from agent.core.state import AgentState
from agent.core.task import AgentTask
from agent.models.providers.mock_provider import MockProvider
from agent.tools.builtin import create_default_tool_registry
from agent.tools.executor import ToolExecutor


@pytest.mark.asyncio
async def test_action_selector_tool_selection():
    registry = create_default_tool_registry()
    executor = ToolExecutor(registry)
    provider = MockProvider()

    task = AgentTask(user_goal="Calculate 15 * 8", conversation_id="conv-1")
    state = AgentState(task_id=task.id, conversation_id="conv-1", user_goal=task.user_goal)
    ctx = AgentContext(
        task=task,
        state=state,
        registry=registry,
        executor=executor,
        provider=provider,
    )

    selector = ActionSelector()
    action = await selector.select_action(state=state, context=ctx)

    assert action.type == ActionType.TOOL_CALL
    assert action.tool_name == "calculator"
    assert "15 * 8" in str(action.arguments)


@pytest.mark.asyncio
async def test_action_selector_final_response():
    registry = create_default_tool_registry()
    executor = ToolExecutor(registry)
    provider = MockProvider()

    task = AgentTask(user_goal="Hello there", conversation_id="conv-1")
    state = AgentState(task_id=task.id, conversation_id="conv-1", user_goal=task.user_goal)
    ctx = AgentContext(
        task=task,
        state=state,
        registry=registry,
        executor=executor,
        provider=provider,
    )

    selector = ActionSelector()
    action = await selector.select_action(state=state, context=ctx)

    assert action.type == ActionType.FINAL_RESPONSE
    assert len(action.content) > 0
