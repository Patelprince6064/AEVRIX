"""Agent configuration dataclasses and default configs for all NOVA specialized agents."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from backend.app.core.config import get_settings


@dataclass
class AgentConfig:
    """Configuration blueprint for a single NOVA agent."""
    agent_id: str
    name: str
    description: str
    capabilities: List[str] = field(default_factory=list)
    allowed_tools: List[str] = field(default_factory=list)
    permission_level: str = "SAFE"
    model_config: Dict[str, Any] = field(default_factory=dict)
    system_instructions: str = ""
    max_timeout: float = 120.0
    max_retries: int = 3
    fallback_agent_id: Optional[str] = None
    enabled: bool = True


# ---------------------------------------------------------------------------
# Default per-agent configurations
# ---------------------------------------------------------------------------

GENERAL_AGENT_CONFIG = AgentConfig(
    agent_id="agent-general",
    name="General Agent",
    description="Default fallback agent that handles general-purpose conversational and utility tasks.",
    capabilities=["general"],
    allowed_tools=[
        "calculator",
        "current_time",
        "text_stats",
    ],
    permission_level="SAFE",
    model_config={"temperature": 0.7},
    system_instructions=(
        "You are NOVA's general-purpose assistant. Handle straightforward questions, "
        "perform simple calculations, provide the current time, and gather basic text "
        "statistics. For tasks requiring specialized skills, indicate that delegation "
        "to a specialist agent is recommended."
    ),
)

RESEARCH_AGENT_CONFIG = AgentConfig(
    agent_id="agent-research",
    name="Research Agent",
    description="Specializes in web research, source evaluation, and citation management.",
    capabilities=["web_research", "source_analysis", "citations"],
    allowed_tools=[
        "web_search",
        "open_url",
        "extract_page",
        "browser_open",
        "browser_read",
        "browser_scroll",
        "browser_back",
        "browser_click",
    ],
    permission_level="SAFE",
    model_config={"temperature": 0.3},
    system_instructions=(
        "You are NOVA's research specialist. Use web search, page extraction, and "
        "browser automation to gather authoritative information. Always cite sources "
        "with URLs, titles, and retrieval dates. Evaluate source credibility before "
        "including findings in your response."
    ),
    fallback_agent_id="agent-general",
)

CODING_AGENT_CONFIG = AgentConfig(
    agent_id="agent-coding",
    name="Coding Agent",
    description="Generates, debugs, and explains code in sandboxed Python environments.",
    capabilities=["code_generation", "code_debugging"],
    allowed_tools=[
        "python_execute",
        "python_analyze",
        "file_read",
        "file_list",
    ],
    permission_level="RESTRICTED",
    model_config={"temperature": 0.2},
    system_instructions=(
        "You are NOVA's coding specialist. Write clean, well-structured Python code "
        "and execute it in the sandbox. Debug errors by reading tracebacks and "
        "iterating. Explain your approach concisely. Never execute code that modifies "
        "the host filesystem outside the sandbox."
    ),
    fallback_agent_id="agent-general",
)

DATA_AGENT_CONFIG = AgentConfig(
    agent_id="agent-data",
    name="Data Agent",
    description="Performs data analysis, statistics, CSV processing, and visualization.",
    capabilities=["data_analysis", "csv_analysis", "statistics", "visualization"],
    allowed_tools=[
        "python_analyze",
        "python_execute",
        "file_read",
        "file_list",
        "file_info",
        "file_search",
    ],
    permission_level="RESTRICTED",
    model_config={"temperature": 0.2},
    system_instructions=(
        "You are NOVA's data analysis specialist. Load tabular datasets, compute "
        "statistics, build aggregations, run correlations, and generate charts. "
        "Always summarize key findings before presenting raw numbers. Use matplotlib "
        "with the Agg backend for visualizations."
    ),
    fallback_agent_id="agent-coding",
)

FILE_AGENT_CONFIG = AgentConfig(
    agent_id="agent-file",
    name="File Agent",
    description="Manages file listing, metadata inspection, reading, searching, and deletion.",
    capabilities=["file_management", "document_generation"],
    allowed_tools=[
        "file_list",
        "file_info",
        "file_read",
        "file_search",
        "file_delete",
    ],
    permission_level="SAFE",
    model_config={"temperature": 0.3},
    system_instructions=(
        "You are NOVA's file management specialist. Help users discover, inspect, "
        "read, search within, and clean up uploaded files. Always confirm before "
        "deleting any file. Present file metadata clearly (name, size, type, date)."
    ),
    fallback_agent_id="agent-general",
)

BROWSER_AGENT_CONFIG = AgentConfig(
    agent_id="agent-browser",
    name="Browser Agent",
    description="Drives browser automation for multi-step web interaction and data extraction.",
    capabilities=["browser_automation", "web_research"],
    allowed_tools=[
        "browser_open",
        "browser_read",
        "browser_scroll",
        "browser_back",
        "browser_click",
        "extract_page",
    ],
    permission_level="SAFE",
    model_config={"temperature": 0.3},
    system_instructions=(
        "You are NOVA's browser automation specialist. Navigate web pages, scroll "
        "through content, click links, and extract structured information. Respect "
        "site boundaries and rate limits. Summarize page content concisely after "
        "each navigation step."
    ),
    fallback_agent_id="agent-research",
)

WRITING_AGENT_CONFIG = AgentConfig(
    agent_id="agent-writing",
    name="Writing Agent",
    description="Produces polished written content including reports, summaries, and documentation.",
    capabilities=["writing", "document_generation"],
    allowed_tools=[
        "text_stats",
        "file_read",
        "file_list",
    ],
    permission_level="SAFE",
    model_config={"temperature": 0.7},
    system_instructions=(
        "You are NOVA's writing specialist. Draft clear, well-structured prose for "
        "reports, summaries, emails, documentation, and creative content. Match tone "
        "and style to the audience. Use text_stats to verify length requirements."
    ),
    fallback_agent_id="agent-general",
)

PLANNING_AGENT_CONFIG = AgentConfig(
    agent_id="agent-planning",
    name="Planning Agent",
    description="Decomposes complex tasks into ordered subtasks with dependencies and priorities.",
    capabilities=["planning"],
    allowed_tools=[
        "current_time",
        "text_stats",
    ],
    permission_level="SAFE",
    model_config={"temperature": 0.4},
    system_instructions=(
        "You are NOVA's planning specialist. Break complex user goals into clear, "
        "ordered subtasks. Identify dependencies between subtasks, estimate effort, "
        "and assign appropriate specialist agents. Present the plan in a structured "
        "format before execution begins."
    ),
    fallback_agent_id="agent-general",
)

VERIFICATION_AGENT_CONFIG = AgentConfig(
    agent_id="agent-verification",
    name="Verification Agent",
    description="Validates outputs, checks factual accuracy, and runs quality assurance.",
    capabilities=["verification"],
    allowed_tools=[
        "web_search",
        "open_url",
        "extract_page",
        "python_execute",
        "file_read",
    ],
    permission_level="SAFE",
    model_config={"temperature": 0.1},
    system_instructions=(
        "You are NOVA's verification specialist. Audit agent outputs for factual "
        "accuracy, logical consistency, completeness, and adherence to requirements. "
        "Cross-check claims against web sources when possible. Report issues with "
        "specific line references and suggested fixes."
    ),
    fallback_agent_id="agent-general",
)


# ---------------------------------------------------------------------------
# Registry of all default agent configs
# ---------------------------------------------------------------------------

DEFAULT_AGENT_CONFIGS: List[AgentConfig] = [
    GENERAL_AGENT_CONFIG,
    RESEARCH_AGENT_CONFIG,
    CODING_AGENT_CONFIG,
    DATA_AGENT_CONFIG,
    FILE_AGENT_CONFIG,
    BROWSER_AGENT_CONFIG,
    WRITING_AGENT_CONFIG,
    PLANNING_AGENT_CONFIG,
    VERIFICATION_AGENT_CONFIG,
]


# ---------------------------------------------------------------------------
# Complete tool registry – all tool names available in the NOVA codebase
# ---------------------------------------------------------------------------

ALL_AVAILABLE_TOOLS: List[str] = [
    # Phase 2 – Built-in utilities
    "calculator",
    "current_time",
    "text_stats",
    # Phase 4 – Web & browser
    "web_search",
    "open_url",
    "extract_page",
    "browser_open",
    "browser_read",
    "browser_scroll",
    "browser_back",
    "browser_click",
    # Phase 5 – Files & sandbox
    "file_list",
    "file_info",
    "file_read",
    "file_search",
    "file_delete",
    "python_analyze",
    "python_execute",
    # Phase 6 – Memory & knowledge
    "memory_search",
    "memory_create",
    "memory_update",
    "memory_delete",
    "memory_list",
]


def get_agent_config(agent_id: str) -> Optional[AgentConfig]:
    """Look up a default agent config by its ID."""
    for cfg in DEFAULT_AGENT_CONFIGS:
        if cfg.agent_id == agent_id:
            return cfg
    return None


def get_agent_config_by_name(name: str) -> Optional[AgentConfig]:
    """Look up a default agent config by its human-readable name."""
    for cfg in DEFAULT_AGENT_CONFIGS:
        if cfg.name == name:
            return cfg
    return None
