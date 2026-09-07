"""File Agent — handles file management, document generation, and file operations."""
import logging
import time
from typing import Any, Dict, List, Optional

from agent.core.message import Message, Role
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.agent_factory import create_agent_nova
from backend.app.core.config import get_settings

logger = logging.getLogger("nova.agents.file")

FILE_KEYWORDS = {
    "file", "document", "create", "generate", "write", "save",
    "read", "list", "delete", "rename", "folder", "directory",
    "export", "import", "upload", "download", "text file",
}

FILE_SYSTEM_PROMPT = """You are AEVRIX's File Agent, specialized in file management and document operations.

Your capabilities:
- List uploaded files (file_list)
- Read file contents (file_read)
- Get file information (file_info)
- Search within files (file_search)
- Execute Python for data processing (python_execute)

RULES:
1. Use file_list to discover available files
2. Use file_read to examine file contents
3. Be careful with file operations — do not delete without explicit instruction
4. Provide clear summaries of file contents
5. Handle errors gracefully"""


class FileAgent(BaseAgent):
    """Agent specialized in file management and document operations."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="file",
            name="FileAgent",
            description="Handles file management, document generation, and file operations.",
            capabilities=["file_management", "document_generation"],
            allowed_tools=["file_list", "file_info", "file_read", "file_search", "python_execute"],
            permission_level="SAFE",
            max_timeout=90.0,
            max_retries=3,
            fallback_agent_id="general",
        )
        self._nova: Optional[Any] = None

    def _get_nova(self):
        if self._nova is None:
            self._nova = create_agent_nova(
                system_prompt=FILE_SYSTEM_PROMPT,
                allowed_tools=self.allowed_tools,
                settings=get_settings(),
                max_steps=8,
                max_tool_calls=10,
                agent_timeout=self.max_timeout,
            )
        return self._nova

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & FILE_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        memory_service = task_context.get("memory_service")
        start_time = time.perf_counter()
        logger.info(f"FileAgent executing: {task[:80]}")

        try:
            nova = self._get_nova()
            messages = [Message(role=Role.USER, content=task)]
            from agent.tools.context import ToolContext
            tool_ctx = ToolContext(conversation_id=conversation_id, user_id=user_id, memory_service=memory_service)

            accumulated = []
            async for event in nova.chat_stream(messages, context=tool_ctx):
                if event.type == "chunk" and event.content:
                    accumulated.append(event.content)

            response_text = "".join(accumulated) or "File operation completed."
            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="completed",
                summary=response_text[:500],
                data={"task": task, "agent": "FileAgent", "capability": "file_management", "response": response_text},
                evidence=[{"type": "file_operation", "content": response_text[:1000]}],
                execution_seconds=elapsed,
            )
        except Exception as e:
            logger.exception(f"FileAgent error: {e}")
            return AgentResult(status="failed", summary=f"File Agent failed: {str(e)[:200]}", errors=[str(e)], execution_seconds=time.perf_counter() - start_time)

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
