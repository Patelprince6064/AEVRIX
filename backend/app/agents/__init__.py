"""AEVRIX Agent Phase 8 – Multi-Agent System package."""
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.config import (
    AgentConfig,
    ALL_AVAILABLE_TOOLS,
    DEFAULT_AGENT_CONFIGS,
    GENERAL_AGENT_CONFIG,
    RESEARCH_AGENT_CONFIG,
    CODING_AGENT_CONFIG,
    DATA_AGENT_CONFIG,
    FILE_AGENT_CONFIG,
    BROWSER_AGENT_CONFIG,
    WRITING_AGENT_CONFIG,
    PLANNING_AGENT_CONFIG,
    VERIFICATION_AGENT_CONFIG,
    get_agent_config,
    get_agent_config_by_name,
)

__all__ = [
    "BaseAgent",
    "AgentCapability",
    "AgentResult",
    "AgentConfig",
    "ALL_AVAILABLE_TOOLS",
    "DEFAULT_AGENT_CONFIGS",
    "GENERAL_AGENT_CONFIG",
    "RESEARCH_AGENT_CONFIG",
    "CODING_AGENT_CONFIG",
    "DATA_AGENT_CONFIG",
    "FILE_AGENT_CONFIG",
    "BROWSER_AGENT_CONFIG",
    "WRITING_AGENT_CONFIG",
    "PLANNING_AGENT_CONFIG",
    "VERIFICATION_AGENT_CONFIG",
    "get_agent_config",
    "get_agent_config_by_name",
]
