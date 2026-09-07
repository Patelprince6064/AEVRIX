"""Coding Agent — handles code generation, execution, debugging, and testing."""
import logging
import time
from typing import Any, Dict, List, Optional

from agent.core.message import Message, Role
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.agent_factory import create_agent_nova
from backend.app.core.config import get_settings

logger = logging.getLogger("nova.agents.coding")

CODE_KEYWORDS = {
    "code", "python", "debug", "fix", "test", "function", "class",
    "script", "program", "implement", "refactor", "compile", "syntax",
    "error", "exception", "module", "import", "write a program",
    "calculate", "compute", "algorithm", "fibonacci", "prime",
    "sort", "binary", "regex", "parse", "data structure",
}

CODING_SYSTEM_PROMPT = """You are AEVRIX's Coding Agent, specialized in programming tasks.

Your capabilities:
- Write Python code using the python_execute tool
- Analyze data with python_analyze
- Debug and fix code errors
- Test code execution
- Read existing code files with file_read

RULES:
1. Write clean, correct, well-structured Python code
2. Always test code by executing it with python_execute
3. Handle errors gracefully and fix them
4. Provide clear explanations of what the code does
5. Use safe coding practices — no destructive operations
6. For calculations, prefer python_execute over calculator for complex logic
7. Always verify output before reporting success
8. Include error handling in generated code"""


class CodingAgent(BaseAgent):
    """Agent specialized in code generation, execution, and debugging."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="coding",
            name="CodingAgent",
            description="Handles code generation, debugging, and Python execution.",
            capabilities=["code_generation", "code_debugging", "python_execution", "testing"],
            allowed_tools=[
                "python_execute", "python_analyze", "file_read",
                "file_list", "file_search", "calculator", "current_time",
            ],
            permission_level="SAFE",
            max_timeout=120.0,
            max_retries=3,
            fallback_agent_id="general",
        )
        self._nova: Optional[Any] = None

    def _get_nova(self):
        if self._nova is None:
            settings = get_settings()
            self._nova = create_agent_nova(
                system_prompt=CODING_SYSTEM_PROMPT,
                allowed_tools=self.allowed_tools,
                settings=settings,
                max_steps=8,
                max_tool_calls=10,
                agent_timeout=self.max_timeout,
            )
        return self._nova

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & CODE_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.12 * len(overlap))
        for phrase in ["write code", "python function", "write a program", "calculate", "compute"]:
            if phrase in task_description.lower():
                return 0.8
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        memory_service = task_context.get("memory_service")
        dependency_outputs = task_context.get("dependency_outputs", {})
        start_time = time.perf_counter()

        logger.info(f"CodingAgent executing: {task[:80]}")

        context_parts = [f"Coding task: {task}"]

        if dependency_outputs:
            for dep_id, dep_data in dependency_outputs.items():
                dep_result = dep_data.get("outputs", {})
                if dep_result.get("summary"):
                    context_parts.append(f"Context from previous step: {dep_result['summary'][:300]}")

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

            response_text = "".join(accumulated) or "Code execution completed."

            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="completed",
                summary=response_text[:500],
                data={
                    "task": task,
                    "agent": "CodingAgent",
                    "capability": "code_generation",
                    "response": response_text,
                },
                evidence=[{"type": "code_execution", "content": response_text[:1000]}],
                execution_seconds=elapsed,
            )

        except Exception as e:
            logger.exception(f"CodingAgent error: {e}")
            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="failed",
                summary=f"Coding Agent failed: {str(e)[:200]}",
                errors=[str(e)],
                execution_seconds=elapsed,
            )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
