from typing import Any, Dict, List, Optional

from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.config import WRITING_AGENT_CONFIG, AgentConfig
from backend.app.core.logging import logger

_WRITING_KEYWORDS = {
    "write", "summarize", "essay", "report", "article", "draft",
    "compose", "narrative", "story", "blog", "content", "copy",
    "editing", "proofread", "paraphrase",
}


class WritingAgent(BaseAgent):
    def __init__(self) -> None:
        cfg: AgentConfig = WRITING_AGENT_CONFIG
        super().__init__(
            agent_id="writing",
            name=cfg.name,
            description="Handles writing, summarization, essays, and report generation.",
            capabilities=cfg.capabilities,
            allowed_tools=cfg.tools,
            max_timeout=cfg.timeout_seconds,
            max_retries=3,
        )
        self._config = cfg

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & _WRITING_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        logger.info(f"WritingAgent executing: {task[:80]}")
        return AgentResult(
            status="completed",
            summary=f"WritingAgent completed writing task: {task[:200]}",
            data={"task": task, "agent": self.name, "capability": "writing"},
        )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str)

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
