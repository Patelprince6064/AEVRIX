"""Writing Agent — handles writing, summarization, and report generation."""
import logging
import time
from typing import Any, Dict, List, Optional

from agent.core.message import Message, Role
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.agent_factory import create_agent_nova
from backend.app.core.config import get_settings

logger = logging.getLogger("nova.agents.writing")

WRITING_KEYWORDS = {
    "write", "summarize", "essay", "report", "article", "draft",
    "compose", "narrative", "story", "blog", "content", "copy",
    "editing", "proofread", "paraphrase",
}

WRITING_SYSTEM_PROMPT = """You are AEVRIX's Writing Agent, specialized in content creation and summarization.

Your capabilities:
- Write essays, reports, and articles
- Summarize long texts
- Edit and proofread content
- Create structured documents
- Read files for reference (file_read)

RULES:
1. Write clear, well-structured content
2. Use appropriate tone and style for the task
3. Support claims with evidence when available
4. Organize with headings and paragraphs
5. Provide concise summaries when requested"""


class WritingAgent(BaseAgent):
    """Agent specialized in writing, summarization, and content creation."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="writing",
            name="WritingAgent",
            description="Handles writing, summarization, essays, and report generation.",
            capabilities=["writing", "summarization", "content_creation"],
            allowed_tools=["file_read", "file_list", "memory_search", "python_analyze"],
            permission_level="SAFE",
            max_timeout=90.0,
            max_retries=3,
            fallback_agent_id="general",
        )
        self._nova: Optional[Any] = None

    def _get_nova(self):
        if self._nova is None:
            self._nova = create_agent_nova(
                system_prompt=WRITING_SYSTEM_PROMPT,
                allowed_tools=self.allowed_tools,
                settings=get_settings(),
                max_steps=6,
                max_tool_calls=8,
                agent_timeout=self.max_timeout,
            )
        return self._nova

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & WRITING_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        memory_service = task_context.get("memory_service")
        dependency_outputs = task_context.get("dependency_outputs", {})
        start_time = time.perf_counter()
        logger.info(f"WritingAgent executing: {task[:80]}")

        prompt_parts = [task]
        if dependency_outputs:
            for dep_id, dep_data in dependency_outputs.items():
                dep_result = dep_data.get("outputs", {})
                if dep_result.get("summary"):
                    prompt_parts.append(f"Reference material: {dep_result['summary'][:500]}")

        try:
            nova = self._get_nova()
            messages = [Message(role=Role.USER, content="\n\n".join(prompt_parts))]
            from agent.tools.context import ToolContext
            tool_ctx = ToolContext(conversation_id=conversation_id, user_id=user_id, memory_service=memory_service)

            accumulated = []
            async for event in nova.chat_stream(messages, context=tool_ctx):
                if event.type == "chunk" and event.content:
                    accumulated.append(event.content)

            response_text = "".join(accumulated) or "Writing task completed."
            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="completed",
                summary=response_text[:500],
                data={"task": task, "agent": "WritingAgent", "capability": "writing", "response": response_text},
                evidence=[{"type": "writing_output", "content": response_text[:1000]}],
                execution_seconds=elapsed,
            )
        except Exception as e:
            logger.exception(f"WritingAgent error: {e}")
            return AgentResult(status="failed", summary=f"Writing Agent failed: {str(e)[:200]}", errors=[str(e)], execution_seconds=time.perf_counter() - start_time)

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
