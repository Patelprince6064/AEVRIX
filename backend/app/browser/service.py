"""BrowserService — core browser automation using Playwright."""
import asyncio
import base64
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple

from backend.app.browser.approval import BrowserApprovalManager
from backend.app.browser.observer import BrowserPageObserver
from backend.app.browser.security import BrowserSecurity, URLValidationResult
from backend.app.browser.state import (
    BrowserAction, BrowserActionType, BrowserObservation,
    BrowserObservationType, BrowserSession, BrowserSessionStatus,
)
from backend.app.core.config import get_settings
from backend.app.core.logging import logger

try:
    from playwright.async_api import async_playwright, Browser, BrowserContext, Page
    PLAYWRIGHT_AVAILABLE = True
except ImportError:
    PLAYWRIGHT_AVAILABLE = False


class BrowserService:
    """Core browser automation service using Playwright."""

    _instance: Optional["BrowserService"] = None

    def __init__(self):
        self.settings = get_settings()
        self.security = BrowserSecurity()
        self.observer = BrowserPageObserver()
        self.approval = BrowserApprovalManager()
        self._playwright = None
        self._browser: Optional[Any] = None
        self._contexts: Dict[str, Any] = {}
        self._pages: Dict[str, Any] = {}
        self._sessions: Dict[str, BrowserSession] = {}
        self._screenshot_dir = Path("data/browser_screenshots")
        self._screenshot_dir.mkdir(parents=True, exist_ok=True)
        self._download_dir = Path("data/browser_downloads")
        self._download_dir.mkdir(parents=True, exist_ok=True)

    @classmethod
    def get_instance(cls) -> "BrowserService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def _ensure_browser(self):
        if not PLAYWRIGHT_AVAILABLE:
            raise RuntimeError("Playwright not installed. Run: pip install playwright && playwright install chromium")
        # Always verify browser is usable before creating contexts
        if self._browser is not None:
            try:
                # Try a trivial operation to verify the connection is alive
                contexts = self._browser.contexts
                self._browser = self._browser  # reference is still valid
            except Exception:
                self._browser = None
                self._playwright = None
        if self._browser is None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(
                headless=self.settings.BROWSER_HEADLESS,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            logger.info("Playwright browser launched (headless=%s)", self.settings.BROWSER_HEADLESS)

    async def create_session(self, user_id: str, metadata: Optional[Dict] = None) -> BrowserSession:
        await self._ensure_browser()
        session = BrowserSession(user_id=user_id, metadata=metadata or {})
        try:
            context = await self._browser.new_context(
                viewport={"width": 1280, "height": 720},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            )
        except Exception:
            # Browser connection may be stale, reinitialize and retry
            self._browser = None
            self._playwright = None
            await self._ensure_browser()
            context = await self._browser.new_context(
                viewport={"width": 1280, "height": 720},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            )
        page = await context.new_page()
        self._contexts[session.session_id] = context
        self._pages[session.session_id] = page
        self._sessions[session.session_id] = session
        session.status = BrowserSessionStatus.READY
        session.started_at = datetime.now(tz=timezone.utc)
        logger.info("Browser session created: %s (user=%s)", session.session_id, user_id)
        return session

    async def close_session(self, session_id: str) -> bool:
        page = self._pages.pop(session_id, None)
        context = self._contexts.pop(session_id, None)
        session = self._sessions.pop(session_id, None)
        if page:
            try:
                await page.close()
            except Exception:
                pass
        if context:
            try:
                await context.close()
            except Exception:
                pass
        if session:
            session.status = BrowserSessionStatus.TERMINATED
            session.ended_at = datetime.now(tz=timezone.utc)
            self.observer.clear_history(session_id)
            self.approval.clear_session(session_id)
            logger.info("Browser session closed: %s", session_id)
        return session is not None

    async def navigate(self, session_id: str, url: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        validation = self.security.validate_url(url)
        if not validation.is_valid:
            return {"success": False, "error": validation.reason}
        page = self._get_page(session_id)
        session.status = BrowserSessionStatus.RUNNING
        try:
            response = await page.goto(validation.normalized_url, wait_until="domcontentloaded",
                                       timeout=self.settings.BROWSER_TIMEOUT_SECONDS * 1000)
            session.current_url = page.url
            session.current_title = await page.title()
            session.increment_navigation()
            status_code = response.status if response else None
            return {"success": True, "url": page.url, "title": session.current_title,
                    "status_code": status_code}
        except Exception as e:
            session.status = BrowserSessionStatus.FAILED
            session.error = str(e)
            return {"success": False, "error": str(e)}

    async def click(self, session_id: str, target: str, selector: Optional[str] = None) -> Dict[str, Any]:
        session = self._get_session(session_id)
        session.status = BrowserSessionStatus.RUNNING
        page = self._get_page(session_id)
        try:
            element = self._resolve_element(page, target, selector)
            await element.scroll_into_view_if_needed()
            await element.click(timeout=5000)
            await page.wait_for_load_state("domcontentloaded", timeout=5000)
            session.current_url = page.url
            session.current_title = await page.title()
            return {"success": True, "target": target, "url": page.url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def type_text(self, session_id: str, target: str, text: str,
                        selector: Optional[str] = None, clear: bool = True) -> Dict[str, Any]:
        session = self._get_session(session_id)
        page = self._get_page(session_id)
        try:
            element = self._resolve_element(page, target, selector)
            if clear:
                await element.fill("")
            await element.type(text, delay=30)
            return {"success": True, "target": target, "text_length": len(text)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def select_option(self, session_id: str, target: str, value: str,
                            selector: Optional[str] = None) -> Dict[str, Any]:
        session = self._get_session(session_id)
        page = self._get_page(session_id)
        try:
            element = self._resolve_element(page, target, selector)
            await element.select_option(value=value)
            return {"success": True, "target": target, "value": value}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def scroll(self, session_id: str, direction: str = "down", amount: int = 500) -> Dict[str, Any]:
        page = self._get_page(session_id)
        try:
            delta = amount if direction == "down" else -amount
            await page.mouse.wheel(0, delta)
            await asyncio.sleep(0.3)
            return {"success": True, "direction": direction, "amount": amount}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def go_back(self, session_id: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        page = self._get_page(session_id)
        try:
            await page.go_back(wait_until="domcontentloaded", timeout=10000)
            session.current_url = page.url
            session.current_title = await page.title()
            session.increment_navigation()
            return {"success": True, "url": page.url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def go_forward(self, session_id: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        page = self._get_page(session_id)
        try:
            await page.go_forward(wait_until="domcontentloaded", timeout=10000)
            session.current_url = page.url
            session.current_title = await page.title()
            session.increment_navigation()
            return {"success": True, "url": page.url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def reload(self, session_id: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        page = self._get_page(session_id)
        try:
            await page.reload(wait_until="domcontentloaded", timeout=10000)
            session.current_url = page.url
            session.current_title = await page.title()
            return {"success": True, "url": page.url}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def wait_for(self, session_id: str, condition: str = "load",
                       timeout: float = 10.0) -> Dict[str, Any]:
        page = self._get_page(session_id)
        try:
            if condition == "load":
                await page.wait_for_load_state("load", timeout=timeout * 1000)
            elif condition == "networkidle":
                await page.wait_for_load_state("networkidle", timeout=timeout * 1000)
            elif condition.startswith("selector:"):
                sel = condition.split(":", 1)[1]
                await page.wait_for_selector(sel, timeout=timeout * 1000)
            else:
                await asyncio.sleep(min(float(condition), 10.0))
            return {"success": True, "condition": condition}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def screenshot(self, session_id: str, full_page: bool = False) -> Dict[str, Any]:
        session = self._get_session(session_id)
        page = self._get_page(session_id)
        try:
            count = session.increment_screenshot()
            filename = f"{session_id}_{count}.png"
            filepath = self._screenshot_dir / filename
            await page.screenshot(path=str(filepath), full_page=full_page)
            session.screenshots.append({"filename": filename, "path": str(filepath),
                                         "timestamp": datetime.now(tz=timezone.utc).isoformat()})
            return {"success": True, "screenshot_id": filename, "path": str(filepath)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def extract_text(self, session_id: str) -> Dict[str, Any]:
        page = self._get_page(session_id)
        try:
            text = await page.inner_text("body")
            return {"success": True, "text": text[:10000], "length": len(text)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def extract_elements(self, session_id: str) -> Dict[str, Any]:
        page = self._get_page(session_id)
        try:
            elements = await self.observer._extract_interactive_elements(page)
            return {"success": True, "elements": elements, "count": len(elements)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def download_file(self, session_id: str, url: str) -> Dict[str, Any]:
        session = self._get_session(session_id)
        validation = self.security.validate_download_url(url)
        if not validation[0]:
            return {"success": False, "error": validation[1]}
        try:
            count = session.increment_download()
            page = self._get_page(session_id)
            async with page.expect_download(timeout=30000) as download_info:
                await page.evaluate(f"window.open('{url}')")
            download = await download_info.value
            filename = f"download_{session_id}_{count}_{download.suggested_filename}"
            filepath = self._download_dir / filename
            await download.save_as(str(filepath))
            session.downloads.append({"filename": filename, "path": str(filepath),
                                       "url": url, "timestamp": datetime.now(tz=timezone.utc).isoformat()})
            return {"success": True, "filename": filename, "path": str(filepath)}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def observe(self, session_id: str) -> List[Dict]:
        page = self._get_page(session_id)
        session = self._get_session(session_id)
        observations = await self.observer.observe_page(session_id, page)
        for obs in observations:
            session.record_observation(obs)
        return [o.to_dict() for o in observations]

    async def execute_action(self, session_id: str, action: BrowserAction) -> Dict[str, Any]:
        session = self._get_session(session_id)
        requires_approval, reason = self.approval.requires_approval(action)
        if requires_approval:
            action.requires_approval = True
            action.approval_reason = reason
            request = self.approval.create_request(session_id, session.user_id, action, reason)
            session.status = BrowserSessionStatus.WAITING_APPROVAL
            return {"success": False, "requires_approval": True,
                    "approval_request": request.to_dict(), "reason": reason}
        result = await self._dispatch_action(session_id, action)
        action.status = "completed" if result.get("success") else "failed"
        action.result = result
        action.completed_at = datetime.now(tz=timezone.utc)
        if not result.get("success"):
            action.error = result.get("error")
        session.record_action(action)
        return result

    async def _dispatch_action(self, session_id: str, action: BrowserAction) -> Dict[str, Any]:
        handlers = {
            BrowserActionType.NAVIGATE.value: lambda: self.navigate(session_id, action.parameters.get("url", "")),
            BrowserActionType.CLICK.value: lambda: self.click(session_id, action.target, action.parameters.get("selector")),
            BrowserActionType.TYPE.value: lambda: self.type_text(session_id, action.target, action.parameters.get("text", ""), action.parameters.get("selector")),
            BrowserActionType.SELECT.value: lambda: self.select_option(session_id, action.target, action.parameters.get("value", ""), action.parameters.get("selector")),
            BrowserActionType.SCROLL.value: lambda: self.scroll(session_id, action.parameters.get("direction", "down"), action.parameters.get("amount", 500)),
            BrowserActionType.GO_BACK.value: lambda: self.go_back(session_id),
            BrowserActionType.GO_FORWARD.value: lambda: self.go_forward(session_id),
            BrowserActionType.RELOAD.value: lambda: self.reload(session_id),
            BrowserActionType.WAIT.value: lambda: self.wait_for(session_id, action.parameters.get("condition", "load"), action.parameters.get("timeout", 10.0)),
            BrowserActionType.SCREENSHOT.value: lambda: self.screenshot(session_id),
            BrowserActionType.EXTRACT_TEXT.value: lambda: self.extract_text(session_id),
            BrowserActionType.EXTRACT_ELEMENTS.value: lambda: self.extract_elements(session_id),
            BrowserActionType.DOWNLOAD.value: lambda: self.download_file(session_id, action.parameters.get("url", "")),
        }
        handler = handlers.get(action.action_type)
        if handler:
            return await handler()
        return {"success": False, "error": f"Unknown action type: {action.action_type}"}

    def get_session(self, session_id: str) -> Optional[BrowserSession]:
        return self._sessions.get(session_id)

    def list_sessions(self, user_id: Optional[str] = None) -> List[Dict]:
        sessions = list(self._sessions.values())
        if user_id:
            sessions = [s for s in sessions if s.user_id == user_id]
        return [s.to_dict() for s in sessions]

    def get_action_history(self, session_id: str) -> List[Dict]:
        session = self._sessions.get(session_id)
        return session.actions if session else []

    def _get_session(self, session_id: str) -> BrowserSession:
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        return session

    def _get_page(self, session_id: str):
        page = self._pages.get(session_id)
        if not page:
            raise ValueError(f"No page for session {session_id}")
        return page

    def _resolve_element(self, page, target: str, selector: Optional[str] = None):
        if selector:
            return page.locator(selector).first
        text_locator = page.get_by_text(target, exact=False).first
        role_locator = page.get_by_role("button", name=target).first
        return text_locator

    async def shutdown(self):
        for session_id in list(self._sessions.keys()):
            await self.close_session(session_id)
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None
        logger.info("BrowserService shut down")
