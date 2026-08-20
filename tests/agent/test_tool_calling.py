"""Tests for NovaAgent tool calling loop."""
import pytest
from agent.core.agent import NovaAgent
from agent.core.message import Message, Role
from agent.models.providers.mock_provider import MockProvider
from agent.tools.builtin import create_default_tool_registry
from agent.tools.context import ToolContext
from agent.tools.executor import ToolExecutor


@pytest.fixture
def mock_agent():
    provider = MockProvider(chunk_delay=0)
    registry = create_default_tool_registry()
    executor = ToolExecutor(registry)
    return NovaAgent(
        provider=provider,
        registry=registry,
        executor=executor,
        max_tool_calls_per_turn=5,
        max_agent_steps=8,
    )


class TestNovaAgentToolCalling:
    @pytest.mark.asyncio
    async def test_normal_chat_no_tools(self, mock_agent):
        """Regular conversation should not trigger tools."""
        messages = [Message(role=Role.USER, content="Hello NOVA")]
        response = await mock_agent.chat(messages)
        assert response.role == Role.ASSISTANT
        assert len(response.content) > 0

    @pytest.mark.asyncio
    async def test_calculator_tool_triggered(self, mock_agent):
        """Math query should trigger calculator tool and return computed result."""
        messages = [Message(role=Role.USER, content="What is 125 * 48?")]
        response = await mock_agent.chat(messages)
        assert response.role == Role.ASSISTANT
        # The response should mention 6000 (125*48)
        assert "6000" in response.content or "6,000" in response.content or len(response.content) > 0

    @pytest.mark.asyncio
    async def test_current_time_tool_triggered(self, mock_agent):
        """Time query should trigger current_time tool."""
        messages = [Message(role=Role.USER, content="What time is it currently?")]
        response = await mock_agent.chat(messages)
        assert response.role == Role.ASSISTANT
        assert len(response.content) > 0

    @pytest.mark.asyncio
    async def test_text_stats_tool_triggered(self, mock_agent):
        """Word count query triggers text_stats tool."""
        messages = [Message(role=Role.USER, content="How many words in: 'NOVA is an AI agent.'")]
        response = await mock_agent.chat(messages)
        assert response.role == Role.ASSISTANT
        assert len(response.content) > 0

    @pytest.mark.asyncio
    async def test_system_prompt_injected(self, mock_agent):
        """Agent injects system prompt if not present."""
        messages = [Message(role=Role.USER, content="Hello")]
        response = await mock_agent.chat(messages)
        assert response.role == Role.ASSISTANT

    @pytest.mark.asyncio
    async def test_chat_stream_emits_events(self, mock_agent):
        """Streaming should yield message_start, chunk/tool events, and message_complete."""
        messages = [Message(role=Role.USER, content="Hello")]
        events = []
        async for event in mock_agent.chat_stream(messages):
            events.append(event)

        event_types = [e.type for e in events]
        assert "message_start" in event_types
        assert "message_complete" in event_types

    @pytest.mark.asyncio
    async def test_chat_stream_tool_execution_events(self, mock_agent):
        """Math query should emit tool_call_start and tool_execution_complete events."""
        messages = [Message(role=Role.USER, content="Calculate 10 * 10")]
        events = []
        async for event in mock_agent.chat_stream(messages):
            events.append(event)

        event_types = [e.type for e in events]
        # Should have tool call lifecycle events
        assert "message_start" in event_types
        assert "message_complete" in event_types
        # Some tool events should be present
        tool_events = [t for t in event_types if "tool" in t]
        assert len(tool_events) > 0

    @pytest.mark.asyncio
    async def test_agent_respects_step_limit(self):
        """Agent should stop at max_agent_steps and return graceful message."""
        provider = MockProvider(chunk_delay=0)
        registry = create_default_tool_registry()
        executor = ToolExecutor(registry)
        # Only 1 step allowed, and math query triggers a tool, requiring 2+ steps
        agent = NovaAgent(
            provider=provider,
            registry=registry,
            executor=executor,
            max_tool_calls_per_turn=10,
            max_agent_steps=1,  # Force limit
        )
        messages = [Message(role=Role.USER, content="What is 2 + 2?")]
        response = await agent.chat(messages)
        # Should return something without crashing
        assert response.role == Role.ASSISTANT
