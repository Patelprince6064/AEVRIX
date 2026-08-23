"""Context container for agent task execution."""
import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from agent.core.state import AgentState
from agent.core.task import AgentTask
from agent.models.base import LLMProvider
from agent.tools.executor import ToolExecutor
from agent.tools.registry import ToolRegistry


@dataclass
class AgentConfig:
    """Configuration and safety bounds for the agent loop."""
    max_agent_steps: int = 15
    max_tool_calls_per_turn: int = 10
    max_retries_per_action: int = 2
    agent_timeout_seconds: float = 120.0
    tool_timeout_seconds: float = 30.0
    enable_planning: bool = True
    enable_replanning: bool = True
    enable_agent_activity: bool = True


@dataclass
class AgentContext:
    """Runtime context containing references to active task, tools, and cancellation signals."""
    task: AgentTask
    state: AgentState
    registry: ToolRegistry
    executor: ToolExecutor
    provider: LLMProvider
    config: AgentConfig = field(default_factory=AgentConfig)
    conversation_id: Optional[str] = None
    user_id: str = "default_user"
    project_id: Optional[str] = None
    memory_service: Optional[Any] = None
    memory_manager: Optional[Any] = None
    cancellation_event: asyncio.Event = field(default_factory=asyncio.Event)
    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_cancelled(self) -> bool:
        return self.cancellation_event.is_set()

    def cancel(self) -> None:
        self.cancellation_event.set()

