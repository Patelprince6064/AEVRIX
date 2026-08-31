"""Unit tests for LLM providers."""
import pytest
from agent.core.message import Message, Role
from agent.models.base import LLMAuthenticationError, LLMProviderError, ResponseType
from agent.models.providers.mock_provider import MockProvider
from agent.models.providers.openai_provider import OpenAIProvider
from agent.tools.builtin import create_default_tool_registry


@pytest.mark.asyncio
async def test_mock_provider_generate_empty_fails():
    provider = MockProvider()
    with pytest.raises(LLMProviderError):
        await provider.generate([])


@pytest.mark.asyncio
async def test_openai_provider_missing_key():
    with pytest.raises(LLMAuthenticationError):
        OpenAIProvider(api_key="")


@pytest.mark.asyncio
async def test_mock_provider_streaming():
    provider = MockProvider(chunk_delay=0)
    messages = [Message(role=Role.USER, content="Hello NOVA")]
    chunks = []
    async for chunk in provider.stream(messages):
        if chunk.type == "delta" and chunk.content:
            chunks.append(chunk.content)

    full_text = "".join(chunks)
    assert "AEVRIX" in full_text or "NOVA" in full_text


@pytest.mark.asyncio
async def test_mock_provider_tool_call_for_math():
    """MockProvider should detect a math question and return a tool_call event."""
    provider = MockProvider(chunk_delay=0)
    registry = create_default_tool_registry()
    tool_schemas = registry.get_schemas()

    messages = [Message(role=Role.USER, content="What is 10 * 5?")]
    response = await provider.generate(messages, tools=tool_schemas)

    assert response.type == ResponseType.TOOL_CALL
    assert len(response.tool_calls) == 1
    assert response.tool_calls[0].name == "calculator"


@pytest.mark.asyncio
async def test_mock_provider_stream_tool_call():
    """MockProvider streaming should emit a tool_call chunk for math queries."""
    provider = MockProvider(chunk_delay=0)
    registry = create_default_tool_registry()
    tool_schemas = registry.get_schemas()

    messages = [Message(role=Role.USER, content="Calculate 7 * 8")]
    tool_chunks = []
    async for chunk in provider.stream(messages, tools=tool_schemas):
        if chunk.type == "tool_call":
            tool_chunks.append(chunk)

    assert len(tool_chunks) == 1
    assert tool_chunks[0].tool_call.name == "calculator"


@pytest.mark.asyncio
async def test_mock_provider_final_response_no_tools():
    """Without tool schemas, provider always returns FINAL_RESPONSE."""
    provider = MockProvider(chunk_delay=0)
    messages = [Message(role=Role.USER, content="What is 2 + 2?")]
    response = await provider.generate(messages, tools=None)

    assert response.type == ResponseType.FINAL_RESPONSE
    assert len(response.content) > 0
