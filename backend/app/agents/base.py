"""Base agent abstract class, capability enum, and result dataclass for AEVRIX Phase 8."""
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional


class AgentCapability(str, Enum):
    """Functional capability tags for agent classification and routing."""
    WEB_RESEARCH = "web_research"
    SOURCE_ANALYSIS = "source_analysis"
    CITATIONS = "citations"
    CODE_GENERATION = "code_generation"
    CODE_DEBUGGING = "code_debugging"
    DATA_ANALYSIS = "data_analysis"
    CSV_ANALYSIS = "csv_analysis"
    STATISTICS = "statistics"
    VISUALIZATION = "visualization"
    FILE_MANAGEMENT = "file_management"
    DOCUMENT_GENERATION = "document_generation"
    BROWSER_AUTOMATION = "browser_automation"
    WRITING = "writing"
    PLANNING = "planning"
    VERIFICATION = "verification"
    GENERAL = "general"


@dataclass
class AgentResult:
    """Structured result returned by an agent after task execution."""
    status: str = "completed"  # completed | failed | cancelled
    summary: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    artifacts: List[Dict[str, Any]] = field(default_factory=list)
    evidence: List[Dict[str, Any]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    model_calls: int = 0
    tool_calls: int = 0
    execution_seconds: float = 0.0

    @property
    def success(self) -> bool:
        return self.status == "completed" and not self.errors

    def to_dict(self) -> Dict[str, Any]:
        return {
            "status": self.status,
            "summary": self.summary,
            "data": self.data,
            "artifacts": self.artifacts,
            "evidence": self.evidence,
            "warnings": self.warnings,
            "errors": self.errors,
            "model_calls": self.model_calls,
            "tool_calls": self.tool_calls,
            "execution_seconds": round(self.execution_seconds, 3),
        }


class BaseAgent(ABC):
    """Abstract base class that every specialized AEVRIX agent must implement."""

    agent_id: str
    name: str
    description: str
    capabilities: List[str]
    allowed_tools: List[str]
    permission_level: str
    system_instructions: str
    max_timeout: float
    max_retries: int
    fallback_agent_id: Optional[str]
    enabled: bool

    def __init__(
        self,
        agent_id: Optional[str] = None,
        name: str = "",
        description: str = "",
        capabilities: Optional[List[str]] = None,
        allowed_tools: Optional[List[str]] = None,
        permission_level: str = "SAFE",
        system_instructions: str = "",
        max_timeout: float = 120.0,
        max_retries: int = 3,
        fallback_agent_id: Optional[str] = None,
        enabled: bool = True,
    ):
        self.agent_id = agent_id or str(uuid.uuid4())
        self.name = name
        self.description = description
        self.capabilities = capabilities or []
        self.allowed_tools = allowed_tools or []
        self.permission_level = permission_level
        self.system_instructions = system_instructions
        self.max_timeout = max_timeout
        self.max_retries = max_retries
        self.fallback_agent_id = fallback_agent_id
        self.enabled = enabled

    @abstractmethod
    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        """Execute a task and return a structured result."""
        raise NotImplementedError

    @abstractmethod
    def can_handle(self, task_description: str) -> float:
        """Return a confidence score (0.0–1.0) for handling the given task."""
        raise NotImplementedError

    @abstractmethod
    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        """Validate that the provided task context meets this agent's input requirements."""
        raise NotImplementedError

    @abstractmethod
    def validate_output(self, result: AgentResult) -> bool:
        """Validate that the produced result meets quality and structural requirements."""
        raise NotImplementedError

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} id={self.agent_id!r} "
            f"name={self.name!r} enabled={self.enabled}>"
        )
