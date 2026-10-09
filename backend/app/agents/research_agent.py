"""Research Agent — handles web research, source analysis, and information synthesis."""
import asyncio
import logging
import time
from typing import Any, Dict, List, Optional

from agent.core.message import Message, Role
from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.config import AgentConfig
from backend.app.agents.agent_factory import create_agent_nova
from backend.app.core.config import get_settings

logger = logging.getLogger("nova.agents.research")

RESEARCH_KEYWORDS = {
    "search", "research", "source", "compare", "citation", "cite",
    "references", "find", "look up", "investigate", "explore",
    "survey", "review", "literature", "academic", "paper", "latest",
    "current", "recent", "news", "information about", "what is",
    "who is", "when did", "how does", "what are",
}

RESEARCH_SYSTEM_PROMPT = """You are AEVRIX's Research Agent, specialized in web research and information gathering.

Your capabilities:
- Web search using the web_search tool
- Reading web pages using open_url and extract_page tools
- Deep web research and documentation crawling using the web_research tool
- Collecting and analyzing sources
- Summarizing findings with citations

RULES:
1. Always use web_search to find current information
2. Use open_url to read relevant pages in detail
3. Use web_research for deep topic research, multi-page crawls, and documentation extraction
4. Collect multiple sources for reliability
5. Summarize findings clearly with source attribution
6. Distinguish between facts and opinions
7. Note when information is outdated or uncertain
8. Provide structured summaries with key findings, sources, and confidence levels
9. Never fabricate sources or information"""


class ResearchAgent(BaseAgent):
    """Agent specialized in web research and source analysis."""

    def __init__(self) -> None:
        cfg: AgentConfig = get_settings() and __import__('backend.app.agents.config', fromlist=['RESEARCH_AGENT_CONFIG']).RESEARCH_AGENT_CONFIG
        super().__init__(
            agent_id="research",
            name="ResearchAgent",
            description="Handles web research, source analysis, and citation tasks.",
            capabilities=["web_research", "source_analysis", "citations", "web_search"],
            allowed_tools=[
                "web_search", "open_url", "extract_page", "web_research", "calculator",
                "current_time", "file_read", "memory_search",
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
                system_prompt=RESEARCH_SYSTEM_PROMPT,
                allowed_tools=self.allowed_tools,
                settings=settings,
                max_steps=10,
                max_tool_calls=12,
                agent_timeout=self.max_timeout,
            )
        return self._nova

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & RESEARCH_KEYWORDS
        if overlap:
            return min(0.9, 0.5 + 0.1 * len(overlap))
        for phrase in ["latest information", "research", "find out", "look up", "what is", "compare"]:
            if phrase in task_description.lower():
                return 0.7
        return 0.1

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        memory_service = task_context.get("memory_service")
        dependency_outputs = task_context.get("dependency_outputs", {})
        start_time = time.perf_counter()

        logger.info(f"ResearchAgent executing: {task[:80]}")

        context_parts = [f"Research task: {task}"]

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

            response_text = "".join(accumulated) or "Research completed."

            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="completed",
                summary=response_text[:500],
                data={
                    "task": task,
                    "agent": "ResearchAgent",
                    "capability": "web_research",
                    "response": response_text,
                },
                evidence=[{"type": "research_result", "content": response_text[:1000]}],
                execution_seconds=elapsed,
            )

        except Exception as e:
            logger.exception(f"ResearchAgent error: {e}")
            elapsed = time.perf_counter() - start_time
            return AgentResult(
                status="failed",
                summary=f"Research Agent failed: {str(e)[:200]}",
                errors=[str(e)],
                execution_seconds=elapsed,
            )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
