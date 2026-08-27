from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field


@dataclass
class AgentConfig:
    name: str
    capabilities: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    enabled: bool = True
    max_steps: int = 15
    timeout_seconds: float = 120.0


GENERAL_AGENT_CONFIG = AgentConfig(
    name="GeneralAgent",
    capabilities=["general"],
    tools=[
        "calculator", "current_time", "text_stats", "web_search",
        "open_url", "file_read", "file_list", "memory_search", "python_analyze",
    ],
)

RESEARCH_AGENT_CONFIG = AgentConfig(
    name="ResearchAgent",
    capabilities=["web_research", "source_analysis", "citations"],
    tools=[
        "web_search", "open_url", "extract_page", "browser_open",
        "browser_read", "browser_scroll", "browser_back", "browser_click",
        "file_read", "memory_search",
    ],
)

CODING_AGENT_CONFIG = AgentConfig(
    name="CodingAgent",
    capabilities=["code_generation", "code_debugging"],
    tools=[
        "python_execute", "python_analyze", "file_read",
        "file_list", "file_search", "calculator",
    ],
)

DATA_AGENT_CONFIG = AgentConfig(
    name="DataAnalysisAgent",
    capabilities=["data_analysis", "csv_analysis", "statistics", "visualization"],
    tools=[
        "python_execute", "python_analyze", "file_read",
        "file_list", "file_search", "calculator",
    ],
)

FILE_AGENT_CONFIG = AgentConfig(
    name="FileAgent",
    capabilities=["file_management", "document_generation"],
    tools=[
        "file_list", "file_info", "file_read", "file_search",
        "file_delete", "python_execute", "python_analyze",
    ],
)

BROWSER_AGENT_CONFIG = AgentConfig(
    name="BrowserAgent",
    capabilities=["browser_automation"],
    tools=[
        "browser_open", "browser_read", "browser_scroll",
        "browser_back", "browser_click", "open_url",
        "extract_page", "web_search",
    ],
)

WRITING_AGENT_CONFIG = AgentConfig(
    name="WritingAgent",
    capabilities=["writing"],
    tools=["file_read", "file_list", "memory_search", "python_analyze"],
)

PLANNING_AGENT_CONFIG = AgentConfig(
    name="PlanningAgent",
    capabilities=["planning"],
    tools=["file_read", "memory_search", "calculator"],
)

VERIFICATION_AGENT_CONFIG = AgentConfig(
    name="VerificationAgent",
    capabilities=["verification"],
    tools=["file_read", "python_analyze", "calculator", "memory_search"],
)

COMPUTER_USE_AGENT_CONFIG = AgentConfig(
    name="ComputerUseAgent",
    capabilities=["computer_use", "browser_automation", "ui_interaction", "form_interaction"],
    tools=[
        "computer_session_create", "computer_session_start", "computer_session_pause",
        "computer_session_resume", "computer_session_cancel", "computer_session_status",
        "computer_action_execute", "computer_action_history", "computer_screenshots",
        "browser_open", "browser_read", "browser_scroll", "browser_back", "browser_click",
        "web_search", "open_url", "extract_page",
    ],
    enabled=True,
    max_steps=30,
    timeout_seconds=300.0,
)

DEFAULT_AGENT_CONFIGS: Dict[str, AgentConfig] = {
    "general": GENERAL_AGENT_CONFIG,
    "research": RESEARCH_AGENT_CONFIG,
    "coding": CODING_AGENT_CONFIG,
    "data_analysis": DATA_AGENT_CONFIG,
    "file": FILE_AGENT_CONFIG,
    "browser": BROWSER_AGENT_CONFIG,
    "writing": WRITING_AGENT_CONFIG,
    "planning": PLANNING_AGENT_CONFIG,
    "verification": VERIFICATION_AGENT_CONFIG,
    "computer_use": COMPUTER_USE_AGENT_CONFIG,
}

ALL_AVAILABLE_TOOLS: List[str] = list({
    tool
    for cfg in DEFAULT_AGENT_CONFIGS.values()
    for tool in cfg.tools
})


def get_agent_config(agent_id: str) -> Optional[AgentConfig]:
    return DEFAULT_AGENT_CONFIGS.get(agent_id)


def get_agent_config_by_name(name: str) -> Optional[AgentConfig]:
    for cfg in DEFAULT_AGENT_CONFIGS.values():
        if cfg.name == name:
            return cfg
    return None
