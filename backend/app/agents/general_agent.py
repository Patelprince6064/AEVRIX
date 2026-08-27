from typing import Any, Dict, List, Optional

from backend.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.agents.config import AGENT_CONFIGS
from backend.app.core.logging import logger


class GeneralAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__()
        cfg = AGENT_CONFIGS[self.name]
        self.capabilities = [AgentCapability(c) for c in cfg["capabilities"]]
        self.tools = cfg["tools"]

    def can_handle(self, task: str) -> float:
        return 0.5

    def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> AgentResult:
        logger.info(f"GeneralAgent executing: {task[:80]}")
        return AgentResult(
            status="completed",
            summary=f"GeneralAgent processed the task: {task[:200]}",
            data={"task": task, "agent": self.name},
            tools_used=[],
        )

    def get_capabilities(self) -> List[AgentCapability]:
        return self.capabilities

    def get_tools(self) -> List[str]:
        return self.tools
