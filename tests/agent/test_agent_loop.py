"""Unit and integration tests for AgentLoop autonomous multi-step execution."""
import asyncio
import pytest
from agent.core.agent import NovaAgent
from agent.core.context import AgentConfig, AgentContext
from agent.core.loop import AgentLoop
from agent.core.message import Message, Role
from agent.core.state import AgentState
from agent.core.task import AgentTask, TaskStatus
from agent.models.providers.mock_provider import MockProvider
from agent.tools.builtin import create_default_tool_registry
from agent.tools.executor import ToolExecutor


@pytest.mark.asyncio
async def test_agent_loop_direct_execution():
    agent = NovaAgent(provider=MockProvider())
    messages = [Message(role=Role.USER, content="Hello NOVA")]
    response = await agent.chat(messages)
    assert "AEVRIX" in response.content or "NOVA" in response.content


@pytest.mark.asyncio
async def test_agent_loop_single_tool():
    agent = NovaAgent(provider=MockProvider())
    messages = [Message(role=Role.USER, content="What is 25 * 18?")]
    response = await agent.chat(messages)
    assert "450" in response.content


@pytest.mark.asyncio
async def test_agent_loop_multistep_planning():
    agent = NovaAgent(provider=MockProvider())
    goal = "Calculate 120 * 15, calculate 500 / 4, and tell me which result is larger."
    messages = [Message(role=Role.USER, content=goal)]

    events = []
    async for ev in agent.chat_stream(messages):
        events.append(ev)

    event_types = [e.type for e in events]
    assert "agent_start" in event_types
    assert "planning_start" in event_types
    assert "planning_complete" in event_types
    assert "tool_execution_complete" in event_types
    assert "agent_completed" in event_types

    # Verify plan was created with steps
    planning_event = next(e for e in events if e.type == "planning_complete")
    assert planning_event.plan is not None
    assert len(planning_event.plan["steps"]) >= 2


@pytest.mark.asyncio
async def test_agent_loop_dependent_workflow():
    agent = NovaAgent(provider=MockProvider())
    goal = "Calculate 1250 * 4. If the result is greater than 3000, calculate the difference."
    messages = [Message(role=Role.USER, content=goal)]

    response = await agent.chat(messages)
    assert "5000" in response.content
    assert "2000" in response.content


@pytest.mark.asyncio
async def test_agent_loop_cancellation():
    registry = create_default_tool_registry()
    tool_exec = ToolExecutor(registry)
    provider = MockProvider()

    task = AgentTask(user_goal="Calculate 120 * 15 and 500 / 4 and compare", conversation_id="conv-cancel")
    state = AgentState(task_id=task.id, conversation_id="conv-cancel", user_goal=task.user_goal)
    cancel_event = asyncio.Event()

    ctx = AgentContext(
        task=task,
        state=state,
        registry=registry,
        executor=tool_exec,
        provider=provider,
        cancellation_event=cancel_event,
    )

    loop = AgentLoop()
    events = []

    # Cancel immediately
    cancel_event.set()

    async for ev in loop.run(task=task, context=ctx):
        events.append(ev)

    event_types = [e.type for e in events]
    assert "agent_cancelled" in event_types
    assert task.status == TaskStatus.CANCELLED


@pytest.mark.asyncio
async def test_agent_loop_max_iterations_safety():
    registry = create_default_tool_registry()
    tool_exec = ToolExecutor(registry)
    provider = MockProvider()

    task = AgentTask(user_goal="Loop test", conversation_id="conv-limit")
    state = AgentState(task_id=task.id, conversation_id="conv-limit", user_goal=task.user_goal, max_iterations=1)

    ctx = AgentContext(
        task=task,
        state=state,
        registry=registry,
        executor=tool_exec,
        provider=provider,
        config=AgentConfig(max_agent_steps=1),
    )

    # Mock action selector that keeps requesting tool calls
    from agent.core.action import Action, ActionType
    class EndlessActionSelector:
        async def select_action_stream(self, **kwargs):
            yield ("action", None, Action(type=ActionType.TOOL_CALL, tool_name="calculator", arguments={"expression": "1 + 1"}))

    loop = AgentLoop(action_selector=EndlessActionSelector())
    events = []

    async for ev in loop.run(task=task, context=ctx):
        events.append(ev)

    event_types = [e.type for e in events]
    assert "agent_failed" in event_types or task.status in (TaskStatus.MAX_ITERATIONS, TaskStatus.COMPLETED)
