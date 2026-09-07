"""Planning Agent — handles task planning and decomposition."""
import logging
import time
from typing import Any, Dict, List, Optional

from agent.core.message import Message, Role
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.agent_factory import create_agent_nova
from backend.app.core.config import get_settings

logger = logging.getLogger("nova.agents.planning")

PLANNING_KEYWORDS = {
    "plan", "organize", "decompose", "strategy", "roadmap",
    "schedule", "prioritize", "outline", "step", "phase",
    "milestone", "task list", "breakdown",
}

PLANNING_SYSTEM_PROMPT = """You are AEVRIX's Planning Agent, specialized in task planning and decomposition.

Your capabilities:
- Break complex tasks into actionable steps
- Create execution plans with dependencies
- Prioritize tasks
- Organize workflows

RULES:
1. Create clear, actionable plans
2. Identify dependencies between steps
3. Prioritize by importance and urgency
4. Be specific about what each step involves
5. Consider resource requirements"""


class PlanningAgent(BaseAgent):
    """Agent specialized in task planning and decomposition."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="planning",
            name="PlanningAgent",
            description="Handles task planning, decomposition, and strategy organization.",
            capabilities=["planning", "task_decomposition"],
            allowed_tools=["file_read", "memory_search", "calculator"],
            permission_level="SAFE",
            max_timeout=60.0,
            max_retries=3,
            fallback_agent_id="general",
        )
        self._nova: Optional[Any] = None

    def _get_nova(self):
        if self._nova is None:
            self._nova = create_agent_nova(
                system_prompt=PLANNING_SYSTEM_PROMPT,
                allowed_tools=self.allowed_tools,
                settings=get_settings(),
                max_steps=5,
                max_tool_calls=5,
                agent_timeout=self.max_timeout,
            )
        return self._nova

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & PLANNING_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        memory_service = task_context.get("memory_service")
        start_time = time.perf_counter()
        logger.info(f"PlanningAgent executing: {task[:80]}")

        try:
            nova = self._get_nova()
            messages = [Message(role=Role.USER, content=task)]
            from agent.tools.context import ToolContext
            tool_ctx = ToolContext(conversation_id=conversation_id, user_id=user_id, memory_service=memory_service)

            accumulated = []
            async for event in nova.chat_stream(messages, context=tool_ctx):
                if event.type == "chunk" and event.content:
                    accumulated.append(event.content)

            response_text = "".join(accumulated) or "Planning completed."
            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="completed",
                summary=response_text[:500],
                data={"task": task, "agent": "PlanningAgent", "capability": "planning", "response": response_text},
                evidence=[{"type": "plan_output", "content": response_text[:1000]}],
                execution_seconds=elapsed,
            )
        except Exception as e:
            logger.exception(f"PlanningAgent error: {e}")
            return AgentResult(status="failed", summary=f"Planning Agent failed: {str(e)[:200]}", errors=[str(e)], execution_seconds=time.perf_counter() - start_time)

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
