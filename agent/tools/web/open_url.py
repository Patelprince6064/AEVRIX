"""Open URL Tool — fetches live webpage content for AEVRIX Agent."""
import logging
import os
import sys
import time
from typing import Any, Dict, Optional

# Ensure project root is in sys.path when executed directly
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import httpx

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema
from agent.tools.web.extract import ContentExtractor
from agent.tools.web.security import URLValidator

logger = logging.getLogger("nova.tools.web.open_url")


class OpenURLTool(BaseTool):
    """Tool to fetch and extract readable content from a given URL."""

    name = "open_url"
    description = (
        "Open a URL and retrieve its full readable content. "
        "Strips HTML markup and extracts clean text, headings, and links from the page."
    )
    permission_level: PermissionLevel = PermissionLevel.SAFE
    category: str = "web"

    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB
    DEFAULT_MAX_PAGE_CHARS = 30000
    DEFAULT_TIMEOUT_SECONDS = 20.0

    USER_AGENT = (
        "Mozilla/5.0 (compatible; AEVRIXBot/1.0; +https://aevrix.ai) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )

    def __init__(
        self,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        max_page_chars: int = DEFAULT_MAX_PAGE_CHARS,
        validator: Optional[URLValidator] = None,
    ):
        self.timeout_seconds = timeout_seconds
        self.max_page_chars = max_page_chars
        self.validator = validator or URLValidator()

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="url",
                    type="string",
                    description="The full URL to open and extract content from (e.g. 'https://example.com/article').",
                    required=True,
                ),
                ParameterProperty(
                    name="max_chars",
                    type="integer",
                    description=f"Maximum characters of content to return (default: {self.DEFAULT_MAX_PAGE_CHARS}).",
                    required=False,
                    default=self.DEFAULT_MAX_PAGE_CHARS,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        start_time = time.perf_counter()
        url = arguments.get("url", "")

        if not url or not isinstance(url, str) or not url.strip():
            return ToolResult.fail(
                tool_name=self.name,
                code="INVALID_URL",
                message="Parameter 'url' must be a non-empty string.",
            )

        url = url.strip()

        try:
            self.validator.validate_url(url)
        except Exception as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="BLOCKED_URL",
                message=str(e),
            )

        try:
            max_chars = int(arguments.get("max_chars", self.DEFAULT_MAX_PAGE_CHARS))
            max_chars = max(100, min(max_chars, 60000))
        except (ValueError, TypeError):
            max_chars = self.DEFAULT_MAX_PAGE_CHARS

        try:
            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=httpx.Timeout(self.timeout_seconds),
                headers={"User-Agent": self.USER_AGENT},
            ) as client:
                response = await client.get(url)
                response.raise_for_status()

                content_type = response.headers.get("content-type", "").lower()
                if "html" not in content_type and "text" not in content_type:
                    return ToolResult.fail(
                        tool_name=self.name,
                        code="UNSUPPORTED_CONTENT_TYPE",
                        message=f"URL returned unsupported content type: {content_type}. Only HTML and text pages are supported.",
                    )

                raw_content = response.text

            extracted = ContentExtractor.extract_from_html(
                html=raw_content,
                url=url,
                max_chars=max_chars,
            )
            elapsed_ms = (time.perf_counter() - start_time) * 1000

            return ToolResult.ok(
                tool_name=self.name,
                output={
                    "url": url,
                    "title": extracted.title,
                    "content": extracted.content,
                    "headings": extracted.headings,
                    "links": extracted.links[:10],
                    "metadata": extracted.metadata,
                },
                metadata={
                    "url": url,
                    "chars": extracted.character_count,
                    "duration_ms": round(elapsed_ms, 2),
                },
            )

        except httpx.TimeoutException:
            return ToolResult.fail(
                tool_name=self.name,
                code="TIMEOUT",
                message=f"Request to '{url}' timed out after {self.timeout_seconds}s.",
            )
        except httpx.HTTPStatusError as e:
            return ToolResult.fail(
                tool_name=self.name,
                code=f"HTTP_{e.response.status_code}",
                message=f"HTTP error {e.response.status_code} fetching '{url}'.",
            )
        except httpx.RequestError as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="REQUEST_ERROR",
                message=f"Network error fetching '{url}': {str(e)}",
            )
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            logger.error(f"OpenURLTool: unexpected error for {url}: {e}")
            return ToolResult.fail(
                tool_name=self.name,
                code="UNEXPECTED_ERROR",
                message=f"Unexpected error fetching '{url}': {str(e)}",
            )


if __name__ == "__main__":
    import asyncio
    import json
    import os
    import sys

    # Ensure workspace root is in sys.path when run directly
    workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    if workspace_root not in sys.path:
        sys.path.insert(0, workspace_root)

    demo_url = sys.argv[1] if len(sys.argv) > 1 else "https://example.com"
    print(f"[*] Running OpenURLTool on: {demo_url}\n" + "=" * 50)
    
    tool = OpenURLTool()
    ctx = ToolContext()
    result = asyncio.run(tool.execute({"url": demo_url}, ctx))

    if result.success:
        print("[+] Status: SUCCESS")
        print(f"[-] Page Title: {result.output.get('title')}")
        print(f"[-] Duration: {result.metadata.get('duration_ms')} ms")
        print(f"[-] Extracted Characters: {result.metadata.get('chars')}")
        print(f"[-] Links Found ({len(result.output.get('links', []))} shown): {result.output.get('links', [])}")
        print("\n--- Preview Content ---")
        content_preview = result.output.get("content", "")[:400]
        print(content_preview + ("..." if len(result.output.get("content", "")) > 400 else ""))
    else:
        err = result.error
        print(f"[-] Status: FAILED ({err.code if err else 'UNKNOWN'}): {err.message if err else 'Unknown error'}")


