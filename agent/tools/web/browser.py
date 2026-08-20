"""Browser Automation Manager and Safe Browser Tools for NOVA Agent."""
import logging
import time
from typing import Any, Dict, Optional
from urllib.parse import urljoin

import httpx

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema
from agent.tools.web.browser_context import (
    BrowserLimitExceededError,
    BrowserSession,
)
from agent.tools.web.security import (
    DisallowedProtocolError,
    SSRFProtectionError,
    URLValidator,
)

logger = logging.getLogger("nova.tools.web.browser")

_BROWSER_AGENT_UA = "Mozilla/5.0 (compatible; NOVABot/1.0; +https://nova-agent.ai)"


class BrowserManager:
    """Manages isolated browser sessions keyed by Agent Task / Conversation ID."""

    _instance: Optional["BrowserManager"] = None

    def __init__(self):
        self._sessions: Dict[str, BrowserSession] = {}

    @classmethod
    def get_instance(cls) -> "BrowserManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def get_or_create_session(
        self,
        task_id: str,
        max_actions: int = 30,
        max_pages: int = 5,
        max_depth: int = 10,
    ) -> BrowserSession:
        """Get or initialize task-isolated session."""
        if not task_id:
            task_id = "default_session"

        if task_id not in self._sessions:
            self._sessions[task_id] = BrowserSession(
                task_id=task_id,
                max_actions=max_actions,
                max_pages=max_pages,
                max_depth=max_depth,
            )
        return self._sessions[task_id]

    def close_session(self, task_id: str) -> None:
        """Clean up finished task session."""
        self._sessions.pop(task_id, None)


# ─── 1. Browser Open Tool ───────────────────────────────────────────────────
class BrowserOpenTool(BaseTool):
    """Tool to open and navigate to a URL in the task's browser session."""

    name = "browser_open"
    description = "Open a URL in the browser session and load the page."
    permission_level = PermissionLevel.SAFE
    category = "browser"

    def __init__(
        self,
        manager: Optional[BrowserManager] = None,
        validator: Optional[URLValidator] = None,
        timeout_seconds: float = 20.0,
    ):
        self.manager = manager or BrowserManager.get_instance()
        self.validator = validator or URLValidator()
        self.timeout_seconds = timeout_seconds

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="url",
                    type="string",
                    description="The web URL to open in the browser.",
                    required=True,
                )
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        start_time = time.perf_counter()
        raw_url = arguments.get("url", "")
        if not raw_url or not isinstance(raw_url, str):
            return ToolResult.fail(
                tool_name=self.name,
                code="INVALID_URL",
                message="URL parameter must be a non-empty string.",
            )

        raw_url = raw_url.strip()

        try:
            validated_url = self.validator.validate_url(raw_url)
        except (SSRFProtectionError, DisallowedProtocolError) as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="ACCESS_DENIED",
                message=f"Access denied: {str(e)}",
            )
        except Exception as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="INVALID_URL",
                message=f"Invalid URL: {str(e)}",
            )

        session = self.manager.get_or_create_session(
            task_id=context.conversation_id or "default_session"
        )

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                follow_redirects=True,
                headers={"User-Agent": _BROWSER_AGENT_UA},
            ) as client:
                resp = await client.get(validated_url)
                if resp.status_code >= 400:
                    return ToolResult.fail(
                        tool_name=self.name,
                        code=f"HTTP_{resp.status_code}",
                        message=f"Failed to load page. HTTP status code {resp.status_code}.",
                    )

                html = resp.text
                page_state = session.open_page(url=validated_url, html=html)
                elapsed_ms = (time.perf_counter() - start_time) * 1000

                return ToolResult.ok(
                    tool_name=self.name,
                    output={
                        "title": page_state.title,
                        "url": page_state.url,
                        "status": "loaded",
                        "content_preview": page_state.content[:1000] + (
                            "..." if len(page_state.content) > 1000 else ""
                        ),
                        "links_count": len(page_state.extracted.links),
                    },
                    metadata={"url": validated_url, "duration_ms": round(elapsed_ms, 2)},
                )
        except BrowserLimitExceededError as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="LIMIT_EXCEEDED",
                message=str(e),
            )
        except httpx.TimeoutException:
            return ToolResult.fail(
                tool_name=self.name,
                code="TIMEOUT",
                message=f"Request timed out after {self.timeout_seconds}s.",
            )
        except Exception as e:
            elapsed_ms = (time.perf_counter() - start_time) * 1000
            logger.error(f"BrowserOpenTool error for {raw_url}: {e}")
            return ToolResult.fail(
                tool_name=self.name,
                code="NAVIGATION_FAILED",
                message=f"Browser navigation failed: {str(e)}",
            )


# ─── 2. Browser Read Tool ────────────────────────────────────────────────────
class BrowserReadTool(BaseTool):
    """Tool to read the currently active page in the browser session."""

    name = "browser_read"
    description = "Read the readable text and headings of the currently opened page in the browser."
    permission_level = PermissionLevel.SAFE
    category = "browser"

    def __init__(self, manager: Optional[BrowserManager] = None):
        self.manager = manager or BrowserManager.get_instance()

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        session = self.manager.get_or_create_session(
            task_id=context.conversation_id or "default_session"
        )
        if not session.current_page:
            return ToolResult.fail(
                tool_name=self.name,
                code="NO_ACTIVE_PAGE",
                message="No active webpage is currently opened in the browser. Use browser_open first.",
            )

        session.record_action()
        page = session.current_page
        return ToolResult.ok(
            tool_name=self.name,
            output={
                "title": page.title,
                "url": page.url,
                "content": page.content,
                "headings": page.extracted.headings,
                "links": page.extracted.links,
                "scroll_position": page.scroll_position,
            },
        )


# ─── 3. Browser Scroll Tool ──────────────────────────────────────────────────
class BrowserScrollTool(BaseTool):
    """Tool to scroll the currently opened webpage."""

    name = "browser_scroll"
    description = "Scroll the active webpage up or down to read more content."
    permission_level = PermissionLevel.SAFE
    category = "browser"

    def __init__(self, manager: Optional[BrowserManager] = None):
        self.manager = manager or BrowserManager.get_instance()

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="direction",
                    type="string",
                    description="Direction to scroll: 'down' or 'up'. Default is 'down'.",
                    required=False,
                    default="down",
                ),
                ParameterProperty(
                    name="amount",
                    type="integer",
                    description="Number of pixels or lines to scroll (default 500).",
                    required=False,
                    default=500,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        session = self.manager.get_or_create_session(
            task_id=context.conversation_id or "default_session"
        )
        if not session.current_page:
            return ToolResult.fail(
                tool_name=self.name,
                code="NO_ACTIVE_PAGE",
                message="No page open to scroll.",
            )

        direction = arguments.get("direction", "down")
        try:
            amount = int(arguments.get("amount", 500))
        except (ValueError, TypeError):
            amount = 500

        try:
            new_pos = session.scroll(direction=direction, amount=amount)
            return ToolResult.ok(
                tool_name=self.name,
                output={
                    "status": "scrolled",
                    "direction": direction,
                    "new_scroll_position": new_pos,
                    "url": session.current_page.url,
                },
            )
        except BrowserLimitExceededError as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="LIMIT_EXCEEDED",
                message=str(e),
            )


# ─── 4. Browser Back Tool ────────────────────────────────────────────────────
class BrowserBackTool(BaseTool):
    """Tool to navigate back to the previous page."""

    name = "browser_back"
    description = "Navigate back to the previous page in the browser history."
    permission_level = PermissionLevel.SAFE
    category = "browser"

    def __init__(self, manager: Optional[BrowserManager] = None):
        self.manager = manager or BrowserManager.get_instance()

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        session = self.manager.get_or_create_session(
            task_id=context.conversation_id or "default_session"
        )
        try:
            prev_page = session.go_back()
            if not prev_page:
                return ToolResult.fail(
                    tool_name=self.name,
                    code="NO_HISTORY",
                    message="No previous page in history to navigate back to.",
                )
            return ToolResult.ok(
                tool_name=self.name,
                output={
                    "status": "navigated_back",
                    "title": prev_page.title,
                    "url": prev_page.url,
                },
            )
        except BrowserLimitExceededError as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="LIMIT_EXCEEDED",
                message=str(e),
            )


# ─── 5. Browser Click Tool (RESTRICTED) ─────────────────────────────────────
class BrowserClickTool(BaseTool):
    """Tool to click a link on the active page (RESTRICTED)."""

    name = "browser_click"
    description = "Click a link or button on the active webpage by its URL or link text (Requires permission)."
    permission_level = PermissionLevel.RESTRICTED
    category = "browser"

    def __init__(
        self,
        manager: Optional[BrowserManager] = None,
        validator: Optional[URLValidator] = None,
        timeout_seconds: float = 20.0,
    ):
        self.manager = manager or BrowserManager.get_instance()
        self.validator = validator or URLValidator()
        self.timeout_seconds = timeout_seconds

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="link_url",
                    type="string",
                    description="The destination link URL to follow.",
                    required=True,
                )
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        link_url = arguments.get("link_url", "")
        if not link_url or not isinstance(link_url, str):
            return ToolResult.fail(
                tool_name=self.name,
                code="INVALID_URL",
                message="Parameter 'link_url' is required.",
            )

        session = self.manager.get_or_create_session(
            task_id=context.conversation_id or "default_session"
        )
        if not session.current_page:
            return ToolResult.fail(
                tool_name=self.name,
                code="NO_ACTIVE_PAGE",
                message="No active page open to click links from.",
            )

        # Resolve relative link if necessary
        full_target_url = urljoin(session.current_page.url, link_url)

        # Validate target
        try:
            validated_target = self.validator.validate_url(full_target_url)
        except Exception as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="ACCESS_DENIED",
                message=f"Click navigation blocked: {str(e)}",
            )

        # Perform navigation
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                follow_redirects=True,
                headers={"User-Agent": _BROWSER_AGENT_UA},
            ) as client:
                resp = await client.get(validated_target)
                if resp.status_code >= 400:
                    return ToolResult.fail(
                        tool_name=self.name,
                        code=f"HTTP_{resp.status_code}",
                        message=f"Clicked link returned HTTP status {resp.status_code}.",
                    )

                page_state = session.open_page(url=validated_target, html=resp.text)
                return ToolResult.ok(
                    tool_name=self.name,
                    output={
                        "status": "clicked_and_navigated",
                        "title": page_state.title,
                        "url": page_state.url,
                    },
                )
        except BrowserLimitExceededError as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="LIMIT_EXCEEDED",
                message=str(e),
            )
        except httpx.TimeoutException:
            return ToolResult.fail(
                tool_name=self.name,
                code="TIMEOUT",
                message=f"Click navigation timed out after {self.timeout_seconds}s.",
            )
        except Exception as e:
            logger.error(f"BrowserClickTool error for {link_url}: {e}")
            return ToolResult.fail(
                tool_name=self.name,
                code="NAVIGATION_FAILED",
                message=f"Click navigation failed: {str(e)}",
            )
