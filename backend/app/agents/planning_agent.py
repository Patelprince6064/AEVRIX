from typing import Any, Dict, List, Optional

from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.config import PLANNING_AGENT_CONFIG, AgentConfig
from backend.app.core.logging import logger

_PLANNING_KEYWORDS = {
    "plan", "organize", "decompose", "strategy", "roadmap",
    "schedule", "prioritize", "outline", "step", "phase",
    "milestone", "task list", "breakdown",
}


class PlanningAgent(BaseAgent):
    def __init__(self) -> None:
        cfg: AgentConfig = PLANNING_AGENT_CONFIG
        super().__init__(
            agent_id="planning",
            name=cfg.name,
            description="Handles task planning, decomposition, and strategy organization.",
            capabilities=cfg.capabilities,
            allowed_tools=cfg.tools,
            max_timeout=cfg.timeout_seconds,
            max_retries=3,
        )
        self._config = cfg

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & _PLANNING_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        logger.info(f"PlanningAgent executing: {task[:80]}")
        return AgentResult(
            status="completed",
            summary=f"PlanningAgent completed planning task: {task[:200]}",
            data={"task": task, "agent": self.name, "capability": "planning"},
        )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str)

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
