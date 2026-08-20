"""Isolated Browser Context and Session Management per Agent Task."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse

from agent.tools.web.extract import ContentExtractor, ExtractedContent
from agent.tools.web.security import URLValidator

logger = logging.getLogger("nova.tools.web.browser_context")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class BrowserLimitExceededError(Exception):
    """Raised when browser action, navigation depth, or page count exceeds safety limits."""
    pass


@dataclass
class BrowserPageState:
    """Snapshot of a loaded webpage within a browser session."""
    url: str
    title: str
    content: str
    extracted: ExtractedContent
    scroll_position: int = 0  # 0 is top
    retrieved_at: datetime = field(default_factory=utc_now)


class BrowserSession:
    """Isolated browser session belonging strictly to a single Agent Task."""

    def __init__(
        self,
        task_id: str,
        max_actions: int = 30,
        max_pages: int = 5,
        max_depth: int = 10,
    ):
        self.task_id = task_id
        self.max_actions = max_actions
        self.max_pages = max_pages
        self.max_depth = max_depth

        self.action_count: int = 0
        self.history: List[BrowserPageState] = []
        self.forward_stack: List[BrowserPageState] = []
        self.current_page: Optional[BrowserPageState] = None
        self.opened_urls: Set[str] = set()

    def record_action(self) -> None:
        """Increment action count and verify limit."""
        self.action_count += 1
        if self.action_count > self.max_actions:
            raise BrowserLimitExceededError(
                f"Browser action limit ({self.max_actions}) exceeded for task {self.task_id}."
            )

    def open_page(self, url: str, html: str) -> BrowserPageState:
        """Navigate to a new page."""
        self.record_action()

        if len(self.opened_urls) >= self.max_pages and url not in self.opened_urls:
            raise BrowserLimitExceededError(
                f"Maximum pages per task ({self.max_pages}) limit reached."
            )

        if len(self.history) >= self.max_depth:
            raise BrowserLimitExceededError(
                f"Maximum navigation depth ({self.max_depth}) limit reached."
            )

        extracted = ContentExtractor.extract_from_html(html, url=url)
        page_state = BrowserPageState(
            url=url,
            title=extracted.title,
            content=extracted.content,
            extracted=extracted,
            scroll_position=0,
        )

        if self.current_page:
            self.history.append(self.current_page)
        
        self.forward_stack.clear()
        self.current_page = page_state
        self.opened_urls.add(url)
        return page_state

    def go_back(self) -> Optional[BrowserPageState]:
        """Navigate back to the previous page in history."""
        self.record_action()
        if not self.history:
            return None

        if self.current_page:
            self.forward_stack.append(self.current_page)

        self.current_page = self.history.pop()
        return self.current_page

    def scroll(self, direction: str = "down", amount: int = 500) -> int:
        """Simulate scrolling up or down."""
        self.record_action()
        if not self.current_page:
            return 0

        if direction.lower() == "down":
            self.current_page.scroll_position += amount
        elif direction.lower() == "up":
            self.current_page.scroll_position = max(0, self.current_page.scroll_position - amount)

        return self.current_page.scroll_position

    def get_summary(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "actions_used": self.action_count,
            "max_actions": self.max_actions,
            "current_url": self.current_page.url if self.current_page else None,
            "current_title": self.current_page.title if self.current_page else None,
            "history_length": len(self.history),
        }
