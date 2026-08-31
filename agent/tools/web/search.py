"""Web Search Tool for AEVRIX Agent."""
import logging
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema
from agent.tools.web.search_provider import (
    SearchProvider,
    SearchProviderFactory,
    SearchResult,
)

logger = logging.getLogger("nova.tools.web.search_tool")


class WebSearchTool(BaseTool):
    """Tool enabling AEVRIX Agent to query the internet and return normalized search results."""

    name = "web_search"
    description = (
        "Search the internet for relevant webpages, articles, documentation, facts, and current information. "
        "Returns a structured list of titles, URLs, and text snippets."
    )
    permission_level: PermissionLevel = PermissionLevel.SAFE
    category: str = "web"

    MAX_QUERY_LENGTH = 300
    DEFAULT_MAX_RESULTS = 5
    DEFAULT_TIMEOUT_SECONDS = 20.0

    def __init__(
        self,
        provider: Optional[SearchProvider] = None,
        max_results_limit: int = 10,
        timeout_seconds: float = 20.0,
    ):
        self.provider = provider or SearchProviderFactory.get_provider()
        self.max_results_limit = max_results_limit
        self.timeout_seconds = timeout_seconds

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="query",
                    type="string",
                    description="The search terms or query keywords to look up on the web.",
                    required=True,
                ),
                ParameterProperty(
                    name="max_results",
                    type="integer",
                    description=f"Maximum number of search results to return (1-{self.max_results_limit}, default {self.DEFAULT_MAX_RESULTS}).",
                    required=False,
                    default=self.DEFAULT_MAX_RESULTS,
                ),
            ],
        )

    def _normalize_and_deduplicate(self, results: List[SearchResult]) -> List[SearchResult]:
        """Normalize URLs and eliminate duplicates."""
        seen_urls = set()
        deduped = []
        rank = 1
        for res in results:
            clean_url = res.url.strip()
            norm_key = clean_url.rstrip("/").lower()
            if norm_key not in seen_urls:
                seen_urls.add(norm_key)
                res.rank = rank
                deduped.append(res)
                rank += 1
        return deduped

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        start_time = time.perf_counter()
        query = arguments.get("query", "")
        if not isinstance(query, str) or not query.strip():
            return ToolResult.fail(
                tool_name=self.name,
                code="EMPTY_QUERY",
                message="Search query cannot be empty or non-string.",
            )

        query = query.strip()
        if len(query) > self.MAX_QUERY_LENGTH:
            return ToolResult.fail(
                tool_name=self.name,
                code="QUERY_TOO_LONG",
                message=f"Search query exceeds maximum allowed length of {self.MAX_QUERY_LENGTH} characters.",
            )

        try:
            max_results_raw = int(arguments.get("max_results", self.DEFAULT_MAX_RESULTS))
            max_results = max(1, min(max_results_raw, self.max_results_limit))
        except (ValueError, TypeError):
            max_results = self.DEFAULT_MAX_RESULTS

        try:
            logger.info(f"Executing web_search for query='{query}', max_results={max_results}")
            raw_results = await self.provider.search(
                query=query,
                max_results=max_results,
                timeout_seconds=self.timeout_seconds,
            )

            deduped = self._normalize_and_deduplicate(raw_results)
            elapsed_ms = (time.perf_counter() - start_time) * 1000

            return ToolResult.ok(
                tool_name=self.name,
                output={
                    "query": query,
                    "total_results": len(deduped),
                    "results": [r.to_dict() for r in deduped],
                },
                metadata={
                    "query": query,
                    "count": len(deduped),
                    "provider": getattr(self.provider, "name", "unknown"),
                    "duration_ms": round(elapsed_ms, 2),
                },
            )

        except Exception as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            logger.error(f"WebSearchTool execution failed: {str(e)}")
            return ToolResult.fail(
                tool_name=self.name,
                code="SEARCH_FAILED",
                message=f"Web search failed: {str(e)}",
            )
