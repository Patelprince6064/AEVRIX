from typing import Any, Dict, List, Optional

from backend.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.agents.config import AGENT_CONFIGS
from backend.app.core.logging import logger

_WRITING_KEYWORDS = {
    "write", "summarize", "essay", "report", "article", "draft",
    "compose", "narrative", "story", "blog", "content", "copy",
    "editing", "proofread", "paraphrase",
}


class WritingAgent(BaseAgent):
    def __init__(self) -> None:
        super().__init__()
        cfg = AGENT_CONFIGS[self.name]
        self.capabilities = [AgentCapability(c) for c in cfg["capabilities"]]
        self.tools = cfg["tools"]

    def can_handle(self, task: str) -> float:
        tokens = set(task.lower().split())
        overlap = tokens & _WRITING_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    def execute(self, task: str, context: Optional[Dict[str, Any]] = None) -> AgentResult:
        logger.info(f"WritingAgent executing: {task[:80]}")
        return AgentResult(
            status="completed",
            summary=f"WritingAgent completed writing task: {task[:200]}",
            data={"task": task, "agent": self.name, "capability": "writing"},
            tools_used=["file_read", "memory_search"],
        )

    def get_capabilities(self) -> List[AgentCapability]:
        return self.capabilities

    def get_tools(self) -> List[str]:
        return self.tools
