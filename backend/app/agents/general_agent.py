from typing import Any, Dict, List, Optional

from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.config import GENERAL_AGENT_CONFIG, AgentConfig
from backend.app.core.logging import logger


class GeneralAgent(BaseAgent):
    def __init__(self) -> None:
        cfg: AgentConfig = GENERAL_AGENT_CONFIG
        super().__init__(
            agent_id="general",
            name=cfg.name,
            description="Handles general-purpose tasks with access to all tools.",
            capabilities=cfg.capabilities,
            allowed_tools=cfg.tools,
            max_timeout=cfg.timeout_seconds,
            max_retries=3,
        )
        self._config = cfg

    def can_handle(self, task_description: str) -> float:
        return 0.5

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        logger.info(f"GeneralAgent executing: {task[:80]}")
        return AgentResult(
            status="completed",
            summary=f"GeneralAgent processed the task: {task[:200]}",
            data={"task": task, "agent": self.name},
        )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str)

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
