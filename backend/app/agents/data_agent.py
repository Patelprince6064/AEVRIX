"""Data Analysis Agent — handles data analysis, CSV processing, and visualization."""
import logging
import time
from typing import Any, Dict, List, Optional

from agent.core.message import Message, Role
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.agent_factory import create_agent_nova
from backend.app.core.config import get_settings

logger = logging.getLogger("nova.agents.data")

DATA_KEYWORDS = {
    "data", "csv", "analyze", "chart", "graph", "statistics",
    "dataset", "plot", "visualize", "correlation", "regression",
    "mean", "median", "histogram", "bar chart", "trend",
}

DATA_SYSTEM_PROMPT = """You are AEVRIX's Data Analysis Agent, specialized in data processing and analysis.

Your capabilities:
- Analyze CSV and data files (python_execute, python_analyze)
- Create visualizations
- Calculate statistics
- Process and transform data
- Read data files (file_read)

RULES:
1. Use Python for all data calculations
2. Verify results before reporting
3. Handle missing data gracefully
4. Provide clear explanations of findings
5. Create visualizations when appropriate
6. Always test code before reporting success"""


class DataAnalysisAgent(BaseAgent):
    """Agent specialized in data analysis, statistics, and visualization."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="data_analysis",
            name="DataAnalysisAgent",
            description="Handles data analysis, CSV processing, statistics, and visualization.",
            capabilities=["data_analysis", "csv_analysis", "statistics", "visualization"],
            allowed_tools=["python_execute", "python_analyze", "file_read", "file_list", "file_search", "calculator"],
            permission_level="SAFE",
            max_timeout=120.0,
            max_retries=3,
            fallback_agent_id="coding",
        )
        self._nova: Optional[Any] = None

    def _get_nova(self):
        if self._nova is None:
            self._nova = create_agent_nova(
                system_prompt=DATA_SYSTEM_PROMPT,
                allowed_tools=self.allowed_tools,
                settings=get_settings(),
                max_steps=10,
                max_tool_calls=12,
                agent_timeout=self.max_timeout,
            )
        return self._nova

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & DATA_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        memory_service = task_context.get("memory_service")
        start_time = time.perf_counter()
        logger.info(f"DataAnalysisAgent executing: {task[:80]}")

        try:
            nova = self._get_nova()
            messages = [Message(role=Role.USER, content=task)]
            from agent.tools.context import ToolContext
            tool_ctx = ToolContext(conversation_id=conversation_id, user_id=user_id, memory_service=memory_service)

            accumulated = []
            async for event in nova.chat_stream(messages, context=tool_ctx):
                if event.type == "chunk" and event.content:
                    accumulated.append(event.content)

            response_text = "".join(accumulated) or "Data analysis completed."
            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="completed",
                summary=response_text[:500],
                data={"task": task, "agent": "DataAnalysisAgent", "capability": "data_analysis", "response": response_text},
                evidence=[{"type": "data_analysis", "content": response_text[:1000]}],
                execution_seconds=elapsed,
            )
        except Exception as e:
            logger.exception(f"DataAnalysisAgent error: {e}")
            return AgentResult(status="failed", summary=f"Data Agent failed: {str(e)[:200]}", errors=[str(e)], execution_seconds=time.perf_counter() - start_time)

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
