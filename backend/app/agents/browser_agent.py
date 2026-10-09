"""Browser Agent — handles browser automation and web navigation."""
import logging
import time
from typing import Any, Dict, List, Optional

from agent.core.message import Message, Role
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.agent_factory import create_agent_nova
from backend.app.core.config import get_settings

logger = logging.getLogger("nova.agents.browser")

BROWSER_KEYWORDS = {
    "browse", "navigate", "scrape", "click", "scroll", "page",
    "website", "url", "link", "webpage", "browser", "open page",
}

BROWSER_SYSTEM_PROMPT = """You are AEVRIX's Browser Agent, specialized in web browsing and page interaction.

Your capabilities:
- Open web pages (browser_open, open_url)
- Read page content (browser_read, extract_page)
- Navigate and scroll (browser_scroll, browser_back)
- Click elements (browser_click)
- Web search (web_search)
- Autonomous multi-step browser tasks (browser_use_task): research, summarize,
  compare public pages, extract structured content with source URLs

RULES:
1. Use browser tools to navigate and read web content
2. Extract relevant information from pages
3. Handle page loading errors gracefully
4. Provide clear summaries of page content
5. Respect rate limits on web requests
6. For multi-step research/summarization tasks, prefer browser_use_task and
   always report its source URLs; never invent URLs or page content"""


class BrowserAgent(BaseAgent):
    """Agent specialized in browser automation and web navigation."""

    def __init__(self) -> None:
        super().__init__(
            agent_id="browser",
            name="BrowserAgent",
            description="Handles browser automation, web navigation, and page scraping.",
            capabilities=["browser_automation"],
            allowed_tools=["browser_open", "browser_read", "browser_scroll", "browser_back", "browser_click", "open_url", "extract_page", "web_search", "browser_use_task"],
            permission_level="SAFE",
            max_timeout=90.0,
            max_retries=3,
            fallback_agent_id="research",
        )
        self._nova: Optional[Any] = None

    def _get_nova(self):
        if self._nova is None:
            self._nova = create_agent_nova(
                system_prompt=BROWSER_SYSTEM_PROMPT,
                allowed_tools=self.allowed_tools,
                settings=get_settings(),
                max_steps=8,
                max_tool_calls=10,
                agent_timeout=self.max_timeout,
            )
        return self._nova

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & BROWSER_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        memory_service = task_context.get("memory_service")
        start_time = time.perf_counter()
        logger.info(f"BrowserAgent executing: {task[:80]}")

        try:
            nova = self._get_nova()
            messages = [Message(role=Role.USER, content=task)]
            from agent.tools.context import ToolContext
            tool_ctx = ToolContext(conversation_id=conversation_id, user_id=user_id, memory_service=memory_service)

            accumulated = []
            async for event in nova.chat_stream(messages, context=tool_ctx):
                if event.type == "chunk" and event.content:
                    accumulated.append(event.content)

            response_text = "".join(accumulated) or "Browser task completed."
            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="completed",
                summary=response_text[:500],
                data={"task": task, "agent": "BrowserAgent", "capability": "browser_automation", "response": response_text},
                evidence=[{"type": "browser_operation", "content": response_text[:1000]}],
                execution_seconds=elapsed,
            )
        except Exception as e:
            logger.exception(f"BrowserAgent error: {e}")
            return AgentResult(status="failed", summary=f"Browser Agent failed: {str(e)[:200]}", errors=[str(e)], execution_seconds=time.perf_counter() - start_time)

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
