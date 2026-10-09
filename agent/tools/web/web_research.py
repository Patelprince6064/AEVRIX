"""Web Research Tool — autonomous Crawl4AI-powered web research & knowledge ingestion.

Invoked through AEVRIX's tool-calling architecture.
Extracts clean Markdown from public websites, crawls related documentation,
synthesizes grounded evidence with traceable source URLs, and optionally ingests
the extracted knowledge into AEVRIX's persistent RAG vector database.
"""
import logging
import time
from typing import Any, Dict, List

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema

logger = logging.getLogger("nova.tools.web.web_research")


class WebResearchTool(BaseTool):
    """Run an autonomous web research & content extraction crawl via Crawl4AI."""

    name = "web_research"
    description = (
        "Research public websites using Crawl4AI: extract clean Markdown documentation, "
        "crawl related pages within bounds, collect grounded evidence with source URLs, "
        "and optionally ingest research into persistent RAG knowledge. Research and read-only "
        "extraction only."
    )
    permission_level: PermissionLevel = PermissionLevel.RESTRICTED
    category: str = "web"

    DEFAULT_MAX_PAGES = 5
    HARD_MAX_PAGES = 15
    DEFAULT_MAX_DEPTH = 2
    HARD_MAX_DEPTH = 3

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="query",
                    type="string",
                    description="Research topic, question, or technology to research (e.g. 'FastAPI dependency injection patterns').",
                    required=True,
                ),
                ParameterProperty(
                    name="start_urls",
                    type="array",
                    description="One or more public starting URLs (http/https).",
                    required=True,
                ),
                ParameterProperty(
                    name="max_pages",
                    type="integer",
                    description=f"Maximum pages to crawl (default {self.DEFAULT_MAX_PAGES}, max {self.HARD_MAX_PAGES}).",
                    required=False,
                    default=self.DEFAULT_MAX_PAGES,
                ),
                ParameterProperty(
                    name="max_depth",
                    type="integer",
                    description=f"Maximum link traversal depth (default {self.DEFAULT_MAX_DEPTH}, max {self.HARD_MAX_DEPTH}).",
                    required=False,
                    default=self.DEFAULT_MAX_DEPTH,
                ),
                ParameterProperty(
                    name="mode",
                    type="string",
                    description="Crawl mode: 'single' (1 page), 'crawl' (multi-page), 'research' (synthesized evidence), or 'structured'.",
                    required=False,
                    default="crawl",
                ),
                ParameterProperty(
                    name="ingest_into_rag",
                    type="boolean",
                    description="Whether to ingest extracted pages into the persistent RAG vector store for future document search.",
                    required=False,
                    default=False,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        start_time = time.perf_counter()
        query = (arguments.get("query", "") or "").strip()
        if not query or len(query) < 3:
            return ToolResult.fail(
                tool_name=self.name,
                code="INVALID_QUERY",
                message="Parameter 'query' must be a descriptive string of at least 3 characters.",
            )

        raw_urls = arguments.get("start_urls", [])
        if isinstance(raw_urls, str):
            raw_urls = [u.strip() for u in raw_urls.split(",") if u.strip()]
        elif not isinstance(raw_urls, list):
            raw_urls = []

        start_urls: List[str] = []
        for u in raw_urls:
            u_clean = str(u).strip()
            if u_clean.startswith("http://") or u_clean.startswith("https://"):
                start_urls.append(u_clean)

        if not start_urls:
            return ToolResult.fail(
                tool_name=self.name,
                code="INVALID_URLS",
                message="Parameter 'start_urls' must include at least one valid public http/https URL.",
            )

        try:
            max_pages = int(arguments.get("max_pages", self.DEFAULT_MAX_PAGES))
        except (ValueError, TypeError):
            max_pages = self.DEFAULT_MAX_PAGES
        max_pages = max(1, min(max_pages, self.HARD_MAX_PAGES))

        try:
            max_depth = int(arguments.get("max_depth", self.DEFAULT_MAX_DEPTH))
        except (ValueError, TypeError):
            max_depth = self.DEFAULT_MAX_DEPTH
        max_depth = max(1, min(max_depth, self.HARD_MAX_DEPTH))

        mode_str = (arguments.get("mode", "crawl") or "crawl").lower().strip()
        ingest_into_rag = bool(arguments.get("ingest_into_rag", False))

        try:
            from backend.app.crawl4ai.adapter import Crawl4AIConfigError
            from backend.app.crawl4ai.schemas import CrawlMode, ResearchTaskRequest
            from backend.app.crawl4ai.service import (
                WebResearchBusy,
                get_web_research_service,
            )

            mode = CrawlMode.CRAWL
            if mode_str in ("single", "research", "structured"):
                mode = CrawlMode(mode_str)

            req = ResearchTaskRequest(
                query=query,
                start_urls=start_urls,
                mode=mode,
                max_pages=max_pages,
                max_depth=max_depth,
                ingest_into_rag=ingest_into_rag,
            )

            service = get_web_research_service()
            user_id = getattr(context, "user_id", "") or "default_user"
            task_resp = await service.submit(user_id=user_id, request=req)

            # Await task completion bounded by tool execution
            poll_interval = 0.5
            total_wait = 180.0
            waited = 0.0

            while waited < total_wait:
                current = service.get(task_resp.task_id, user_id)
                if current and current.status.value in ("completed", "failed", "cancelled"):
                    task_resp = current
                    break
                await asyncio_sleep(poll_interval)
                waited += poll_interval

            duration_ms = (time.perf_counter() - start_time) * 1000

            if task_resp.status.value == "failed":
                return ToolResult.fail(
                    tool_name=self.name,
                    code="RESEARCH_FAILED",
                    message=task_resp.error or "Web research failed",
                    duration_ms=duration_ms,
                )

            data = {
                "task_id": task_resp.task_id,
                "status": task_resp.status.value,
                "query": task_resp.query,
                "summary": task_resp.summary,
                "pages_count": task_resp.pages_count,
                "sources": [p.canonical_url or p.url for p in task_resp.pages if p.success],
                "evidence": [e.model_dump() for e in task_resp.evidence],
                "ingested_into_rag": task_resp.ingested,
                "ingested_document_id": task_resp.ingested_document_id,
            }

            return ToolResult.ok(
                tool_name=self.name,
                output=data,
                duration_ms=duration_ms,
            )

        except Crawl4AIConfigError as exc:
            return ToolResult.fail(
                tool_name=self.name,
                code="CRAWL4AI_UNAVAILABLE",
                message=str(exc),
                duration_ms=(time.perf_counter() - start_time) * 1000,
            )
        except WebResearchBusy as exc:
            return ToolResult.fail(
                tool_name=self.name,
                code="CRAWL_CAPACITY_REACHED",
                message=str(exc),
                duration_ms=(time.perf_counter() - start_time) * 1000,
            )
        except Exception as exc:
            logger.exception("Unexpected error in web_research tool")
            return ToolResult.fail(
                tool_name=self.name,
                code="EXECUTION_ERROR",
                message=f"Web research execution error: {exc}",
                duration_ms=(time.perf_counter() - start_time) * 1000,
            )


async def asyncio_sleep(delay: float):
    import asyncio
    await asyncio.sleep(delay)
