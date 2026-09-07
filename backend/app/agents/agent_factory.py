"""Factory for creating LLM-backed NovaAgent instances with restricted tool registries."""
import logging
from typing import List, Optional

logger = logging.getLogger("nova.agents.factory")


def create_restricted_registry(allowed_tool_names: List[str]):
    """Create a tool registry containing only the specified tools."""
    from agent.tools.builtin import create_default_tool_registry
    from agent.tools.registry import ToolRegistry

    full_registry = create_default_tool_registry()
    restricted = ToolRegistry()

    for tool_name in allowed_tool_names:
        tool = full_registry.get(tool_name)
        if tool:
            restricted.register(tool)
        else:
            logger.warning(f"Tool '{tool_name}' not found in default registry, skipping")

    return restricted


def create_agent_nova(
    system_prompt: str,
    allowed_tools: List[str],
    settings=None,
    max_steps: int = 10,
    max_tool_calls: int = 15,
    agent_timeout: float = 120.0,
    tool_timeout: float = 30.0,
):
    """Create a NovaAgent instance configured for a specialized agent role."""
    from agent.core.agent import NovaAgent
    from agent.tools.executor import ToolExecutor
    from backend.app.core.config import get_settings

    settings = settings or get_settings()

    from backend.app.services.chat_service import get_llm_provider
    provider = get_llm_provider(settings)
    registry = create_restricted_registry(allowed_tools)
    executor = ToolExecutor(registry=registry, default_timeout_seconds=tool_timeout)

    return NovaAgent(
        provider=provider,
        registry=registry,
        executor=executor,
        system_prompt=system_prompt,
        max_tool_calls_per_turn=max_tool_calls,
        max_agent_steps=max_steps,
        max_retries_per_action=2,
        agent_timeout_seconds=agent_timeout,
        tool_timeout_seconds=tool_timeout,
        enable_planning=True,
        enable_replanning=True,
        enable_agent_activity=False,
    )
