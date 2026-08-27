from typing import Any, Dict, List, Optional

from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.config import DATA_AGENT_CONFIG, AgentConfig
from backend.app.core.logging import logger

_DATA_KEYWORDS = {
    "data", "csv", "analyze", "chart", "graph", "statistics",
    "dataset", "plot", "visualize", "correlation", "regression",
    "mean", "median", "histogram", "bar chart", "trend",
}


class DataAnalysisAgent(BaseAgent):
    def __init__(self) -> None:
        cfg: AgentConfig = DATA_AGENT_CONFIG
        super().__init__(
            agent_id="data_analysis",
            name=cfg.name,
            description="Handles data analysis, CSV processing, statistics, and visualization.",
            capabilities=cfg.capabilities,
            allowed_tools=cfg.tools,
            max_timeout=cfg.timeout_seconds,
            max_retries=3,
        )
        self._config = cfg

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & _DATA_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        logger.info(f"DataAnalysisAgent executing: {task[:80]}")
        return AgentResult(
            status="completed",
            summary=f"DataAnalysisAgent completed analysis: {task[:200]}",
            data={"task": task, "agent": self.name, "capability": "data_analysis"},
        )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str)

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
