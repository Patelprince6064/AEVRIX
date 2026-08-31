"""Unit tests for NovaAgent."""
import pytest
from agent.core.agent import AgentEvent, NovaAgent
from agent.core.message import Message, Role
from agent.models.providers.mock_provider import MockProvider


@pytest.mark.asyncio
async def test_nova_agent_chat():
    provider = MockProvider(model="test-mock", chunk_delay=0)
    agent = NovaAgent(provider=provider, system_prompt="You are a test assistant.")

    messages = [Message(role=Role.USER, content="Hello NOVA")]
    response = await agent.chat(messages)

    assert response.role == Role.ASSISTANT
    assert len(response.content) > 0
    assert "AEVRIX" in response.content or "NOVA" in response.content


@pytest.mark.asyncio
async def test_nova_agent_chat_stream():
    """chat_stream should yield AgentEvent objects including message_start/complete."""
    provider = MockProvider(model="test-mock", chunk_delay=0)
    agent = NovaAgent(provider=provider)

    messages = [Message(role=Role.USER, content="Hello")]
    events = []
    async for event in agent.chat_stream(messages):
        events.append(event)
        assert isinstance(event, AgentEvent)

    event_types = [e.type for e in events]
    assert "message_start" in event_types
    assert "message_complete" in event_types


@pytest.mark.asyncio
async def test_nova_agent_chat_stream_has_chunks():
    """Streaming a simple query should produce chunk events."""
    provider = MockProvider(model="test-mock", chunk_delay=0)
    agent = NovaAgent(provider=provider)

    messages = [Message(role=Role.USER, content="Hello NOVA")]
    chunk_events = []
    async for event in agent.chat_stream(messages):
        if event.type == "chunk":
            chunk_events.append(event.content)

    full_text = "".join(chunk_events)
    assert len(full_text) > 0


def test_prepare_messages_injects_system():
    provider = MockProvider(model="test-mock")
    agent = NovaAgent(provider=provider, system_prompt="System Prompt Here")

    user_msg = Message(role=Role.USER, content="Hi")
    prepared = agent._prepare_messages([user_msg])

    assert len(prepared) == 2
    assert prepared[0].role == Role.SYSTEM
    assert prepared[0].content == "System Prompt Here"
    assert prepared[1].content == "Hi"
