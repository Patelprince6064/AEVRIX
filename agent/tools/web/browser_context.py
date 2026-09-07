"""Isolated Browser Context and Session Management per Agent Task."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import logging
import os
import sys
from typing import Any, Dict, List, Optional, Set

# Ensure project root is in sys.path when executed directly
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from agent.tools.web.extract import ContentExtractor, ExtractedContent

logger = logging.getLogger("nova.tools.web.browser_context")


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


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


if __name__ == "__main__":
    import json

    print("=" * 60)
    print(" BrowserSession & BrowserContext Demo")
    print("=" * 60)

    # 1. Initialize session
    session = BrowserSession(task_id="demo_task_001", max_actions=10, max_pages=3, max_depth=5)
    print(f"[*] Initialized BrowserSession for task: {session.task_id}")

    # 2. Open first page
    html_page_1 = """
    <!DOCTYPE html>
    <html>
    <head><title>Nova Agent Documentation</title></head>
    <body>
        <h1>Welcome to Nova Agent</h1>
        <p>Nova is an intelligent autonomous assistant system.</p>
        <a href="https://example.com/features">Features</a>
    </body>
    </html>
    """
    page1 = session.open_page("https://example.com/docs", html_page_1)
    print(f"[+] Opened page 1: '{page1.title}' ({page1.url})")
    print(f"    - Characters extracted: {len(page1.content)}")
    print(f"    - Links discovered: {page1.extracted.links}")

    # 3. Simulate scroll
    new_scroll = session.scroll("down", amount=300)
    print(f"[+] Scrolled down: scroll_position = {new_scroll}px")

    # 4. Open second page
    html_page_2 = """
    <!DOCTYPE html>
    <html>
    <head><title>Nova Features</title></head>
    <body>
        <h1>Features & Capabilities</h1>
        <p>Web browsing, sandbox execution, tool integration.</p>
    </body>
    </html>
    """
    page2 = session.open_page("https://example.com/features", html_page_2)
    print(f"[+] Opened page 2: '{page2.title}' ({page2.url})")

    # 5. Navigate back
    prev_page = session.go_back()
    print(f"[+] Navigated back to: '{prev_page.title if prev_page else 'None'}' ({prev_page.url if prev_page else ''})")

    # 6. Print summary
    print("\n--- Session Summary ---")
    print(json.dumps(session.get_summary(), indent=2))
    print("=" * 60)
    print("[OK] BrowserContext executed successfully!")
