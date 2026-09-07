"""General Agent — handles general-purpose tasks with access to all tools."""
import logging
import time
from typing import Any, Dict, List, Optional

from agent.core.message import Message, Role
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.agent_factory import create_agent_nova
from backend.app.core.config import get_settings

logger = logging.getLogger("nova.agents.general")

GENERAL_SYSTEM_PROMPT = """You are AEVRIX's General Agent, a versatile assistant with access to multiple tools.

Your capabilities include:
- Mathematical calculations (calculator tool)
- Current time and timezone queries (current_time tool)
- Text analysis (text_stats tool)
- Web search (web_search tool)
- Web page reading (open_url, extract_page tools)
- File operations (file_read, file_list, file_search tools)
- Memory search (memory_search tool)
- Python code execution (python_execute tool)

RULES:
1. Use tools only when clearly needed
2. Provide clear, concise, accurate responses
3. Cite sources when using web search results
4. Be helpful and thorough
5. If a task seems complex, consider that it might need specialized agents"""


class GeneralAgent(BaseAgent):
    """Agent for general-purpose tasks with broad tool access."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="general",
            name="GeneralAgent",
            description="Handles general-purpose tasks with access to all tools.",
            capabilities=["general", "reasoning", "conversation"],
            allowed_tools=[
                "calculator", "current_time", "text_stats",
                "web_search", "open_url", "extract_page",
                "file_read", "file_list", "file_search",
                "memory_search", "python_execute", "python_analyze",
            ],
            permission_level="SAFE",
            max_timeout=120.0,
            max_retries=3,
            fallback_agent_id=None,
        )
        self._nova: Optional[Any] = None

    def _get_nova(self):
        if self._nova is None:
            settings = get_settings()
            self._nova = create_agent_nova(
                system_prompt=GENERAL_SYSTEM_PROMPT,
                allowed_tools=self.allowed_tools,
                settings=settings,
                max_steps=10,
                max_tool_calls=10,
                agent_timeout=self.max_timeout,
            )
        return self._nova

    def can_handle(self, task_description: str) -> float:
        return 0.5

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        memory_service = task_context.get("memory_service")
        dependency_outputs = task_context.get("dependency_outputs", {})
        start_time = time.perf_counter()

        logger.info(f"GeneralAgent executing: {task[:80]}")

        context_parts = [f"Task: {task}"]

        if dependency_outputs:
            for dep_id, dep_data in dependency_outputs.items():
                dep_result = dep_data.get("outputs", {})
                if dep_result.get("summary"):
                    context_parts.append(f"Previous result: {dep_result['summary'][:300]}")

        prompt = "\n\n".join(context_parts)

        try:
            nova = self._get_nova()
            messages = [Message(role=Role.USER, content=prompt)]

            from agent.tools.context import ToolContext
            tool_ctx = ToolContext(
                conversation_id=conversation_id,
                user_id=user_id,
                memory_service=memory_service,
            )

            accumulated = []
            async for event in nova.chat_stream(messages, context=tool_ctx):
                if event.type == "chunk" and event.content:
                    accumulated.append(event.content)

            response_text = "".join(accumulated) or "Task completed."

            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="completed",
                summary=response_text[:500],
                data={
                    "task": task,
                    "agent": "GeneralAgent",
                    "response": response_text,
                },
                evidence=[{"type": "general_result", "content": response_text[:1000]}],
                execution_seconds=elapsed,
            )

        except Exception as e:
            logger.exception(f"GeneralAgent error: {e}")
            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="failed",
                summary=f"General Agent failed: {str(e)[:200]}",
                errors=[str(e)],
                execution_seconds=elapsed,
            )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
