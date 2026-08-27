from typing import Any, Dict, List, Optional

from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.config import CODING_AGENT_CONFIG, AgentConfig
from backend.app.core.logging import logger

_CODE_KEYWORDS = {
    "code", "python", "debug", "fix", "test", "function", "class",
    "script", "program", "implement", "refactor", "compile", "syntax",
    "error", "exception", "module", "import", "write a program",
}


class CodingAgent(BaseAgent):
    def __init__(self) -> None:
        cfg: AgentConfig = CODING_AGENT_CONFIG
        super().__init__(
            agent_id="coding",
            name=cfg.name,
            description="Handles code generation, debugging, and Python execution.",
            capabilities=cfg.capabilities,
            allowed_tools=cfg.tools,
            max_timeout=cfg.timeout_seconds,
            max_retries=3,
        )
        self._config = cfg

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & _CODE_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        logger.info(f"CodingAgent executing: {task[:80]}")
        return AgentResult(
            status="completed",
            summary=f"CodingAgent completed code task: {task[:200]}",
            data={"task": task, "agent": self.name, "capability": "code_generation"},
        )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str)

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
