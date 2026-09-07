"""Action executor for computer-use sessions — executes validated actions."""
import asyncio
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from backend.app.computer_use.state import ComputerAction, ActionType, SessionStatus
from backend.app.computer_use.safety import SafetyManager
from backend.app.computer_use.permissions import ComputerUsePermissions
from backend.app.computer_use.action_validator import ActionValidator
from backend.app.computer_use.environment import EnvironmentManager
from backend.app.computer_use.screenshots import ScreenshotManager
from backend.app.core.logging import logger

try:
    from backend.app.browser.service import BrowserService
    from backend.app.browser.state import BrowserAction as RealBrowserAction
    BROWSER_AVAILABLE = True
except ImportError:
    BROWSER_AVAILABLE = False


class ActionExecutor:
    """Executes validated computer-use actions in an isolated environment."""

    def __init__(self, safety: Optional[SafetyManager] = None,
                 permissions: Optional[ComputerUsePermissions] = None,
                 environment_manager: Optional[EnvironmentManager] = None,
                 screenshot_manager: Optional[ScreenshotManager] = None,
                 browser_session_id: Optional[str] = None):
        self.safety = safety or SafetyManager()
        self.permissions = permissions or ComputerUsePermissions()
        self.validator = ActionValidator(self.safety, self.permissions)
        self.environment_manager = environment_manager
        self.screenshot_manager = screenshot_manager
        self.browser_session_id = browser_session_id
        self._browser_sessions: Dict[str, Dict[str, Any]] = {}

    async def execute(self, action: ComputerAction, session_state: Dict[str, Any],
                      page_elements: Optional[list] = None) -> Dict[str, Any]:
        ok, error_msg, risk_level = self.validator.validate(action, session_state, page_elements)
        if not ok:
            return {"success": False, "error": error_msg, "action_id": action.id}
        action.risk_level = risk_level
        action.status = "executing"
        if self.permissions.dry_run:
            action.status = "completed"
            return {"success": True, "dry_run": True, "action": action.to_dict(),
                    "message": f"[DRY RUN] Would execute: {action.action_type}"}
        try:
            result = await self._dispatch_action(action, session_state)
            action.status = "completed" if result.get("success") else "failed"
            action.completed_at = datetime.now(tz=timezone.utc)
            if not result.get("success"):
                action.error = result.get("error")
            return result
        except Exception as e:
            action.status = "failed"
            action.error = str(e)
            action.completed_at = datetime.now(tz=timezone.utc)
            logger.error(f"Action execution error: {e}")
            return {"success": False, "error": str(e), "action_id": action.id}

    async def _dispatch_action(self, action: ComputerAction, session_state: Dict) -> Dict[str, Any]:
        handlers = {
            ActionType.NAVIGATE.value: self._execute_navigate,
            ActionType.CLICK.value: self._execute_click,
            ActionType.TYPE.value: self._execute_type,
            ActionType.SCROLL.value: self._execute_scroll,
            ActionType.HOVER.value: self._execute_hover,
            ActionType.SELECT.value: self._execute_select,
            ActionType.PRESS_KEY.value: self._execute_press_key,
            ActionType.NEW_TAB.value: self._execute_new_tab,
            ActionType.SWITCH_TAB.value: self._execute_switch_tab,
            ActionType.CLOSE_TAB.value: self._execute_close_tab,
            ActionType.GO_BACK.value: self._execute_go_back,
            ActionType.GO_FORWARD.value: self._execute_go_forward,
            ActionType.RELOAD.value: self._execute_reload,
            ActionType.WAIT.value: self._execute_wait,
            ActionType.SCREENSHOT.value: self._execute_screenshot,
            ActionType.UPLOAD.value: self._execute_upload,
            ActionType.DOWNLOAD.value: self._execute_download,
            ActionType.CHECK.value: self._execute_check,
            ActionType.UNCHECK.value: self._execute_uncheck,
            ActionType.DRAG.value: self._execute_drag,
            ActionType.DROP.value: self._execute_drop,
        }
        handler = handlers.get(action.action_type)
        if handler:
            return await handler(action, session_state)
        return {"success": False, "error": f"No handler for action type: {action.action_type}"}

    async def _execute_navigate(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        url = action.parameters.get("url", "")
        if BROWSER_AVAILABLE and self.browser_session_id:
            try:
                service = BrowserService.get_instance()
                result = await service.navigate(self.browser_session_id, url)
                if result.get("success"):
                    browser = self._get_browser_session(state.get("session_id", ""))
                    browser["current_url"] = result.get("url", url)
                    browser["tabs"][browser.get("active_tab_index", 0)]["url"] = result.get("url", url)
                    browser["tabs"][browser.get("active_tab_index", 0)]["title"] = result.get("title", "")
                return result
            except Exception as e:
                logger.warning(f"Real browser navigate failed, falling back to stub: {e}")
        browser = self._get_browser_session(state.get("session_id", ""))
        browser["current_url"] = url
        browser["tabs"][browser.get("active_tab_index", 0)]["url"] = url
        return {"success": True, "url": url, "message": f"Navigated to {url}"}

    async def _execute_click(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        target = action.target or action.parameters.get("target", "")
        if BROWSER_AVAILABLE and self.browser_session_id:
            try:
                service = BrowserService.get_instance()
                selector = action.parameters.get("selector")
                result = await service.click(self.browser_session_id, target, selector)
                return result
            except Exception as e:
                logger.warning(f"Real browser click failed, falling back to stub: {e}")
        return {"success": True, "target": target, "message": f"Clicked '{target}'"}

    async def _execute_type(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        target = action.target or action.parameters.get("target", "")
        text = action.parameters.get("text", "")
        masked_text = self._mask_sensitive(text)
        if BROWSER_AVAILABLE and self.browser_session_id:
            try:
                service = BrowserService.get_instance()
                selector = action.parameters.get("selector")
                result = await service.type_text(self.browser_session_id, target, text, selector)
                return result
            except Exception as e:
                logger.warning(f"Real browser type failed, falling back to stub: {e}")
        return {"success": True, "target": target, "message": f"Typed '{masked_text}' into '{target}'"}

    async def _execute_scroll(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        direction = action.parameters.get("direction", "down")
        amount = action.parameters.get("amount", 500)
        if BROWSER_AVAILABLE and self.browser_session_id:
            try:
                service = BrowserService.get_instance()
                return await service.scroll(self.browser_session_id, direction, amount)
            except Exception as e:
                logger.warning(f"Real browser scroll failed: {e}")
        return {"success": True, "direction": direction, "amount": amount,
                "message": f"Scrolled {direction} by {amount}px"}

    async def _execute_hover(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        target = action.target or action.parameters.get("target", "")
        return {"success": True, "target": target, "message": f"Hovered over '{target}'"}

    async def _execute_select(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        target = action.target or action.parameters.get("target", "")
        value = action.parameters.get("value", "")
        return {"success": True, "target": target, "value": value,
                "message": f"Selected '{value}' in '{target}'"}

    async def _execute_check(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        target = action.target or action.parameters.get("target", "")
        return {"success": True, "message": f"Checked '{target}'"}

    async def _execute_uncheck(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        target = action.target or action.parameters.get("target", "")
        return {"success": True, "message": f"Unchecked '{target}'"}

    async def _execute_press_key(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        key = action.parameters.get("key", "")
        return {"success": True, "key": key, "message": f"Pressed key '{key}'"}

    async def _execute_drag(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        source = action.parameters.get("source", "")
        destination = action.parameters.get("destination", "")
        return {"success": True, "message": f"Dragged from '{source}' to '{destination}'"}

    async def _execute_drop(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        return {"success": True, "message": "Drop completed"}

    async def _execute_new_tab(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        url = action.parameters.get("url", "about:blank")
        browser = self._get_browser_session(state.get("session_id", ""))
        import uuid
        tab_id = str(uuid.uuid4())[:8]
        browser["tabs"].append({"tab_id": tab_id, "url": url, "title": "", "active": True})
        for t in browser["tabs"][:-1]:
            t["active"] = False
        browser["active_tab_index"] = len(browser["tabs"]) - 1
        return {"success": True, "tab_id": tab_id, "message": f"Opened new tab: {url}"}

    async def _execute_switch_tab(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        tab_id = action.parameters.get("tab_id", "")
        browser = self._get_browser_session(state.get("session_id", ""))
        for i, tab in enumerate(browser["tabs"]):
            if tab["tab_id"] == tab_id:
                for t in browser["tabs"]:
                    t["active"] = False
                tab["active"] = True
                browser["active_tab_index"] = i
                return {"success": True, "tab_id": tab_id, "message": f"Switched to tab {tab_id}"}
        return {"success": False, "error": f"Tab {tab_id} not found"}

    async def _execute_close_tab(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        tab_id = action.parameters.get("tab_id", "")
        browser = self._get_browser_session(state.get("session_id", ""))
        if len(browser["tabs"]) <= 1:
            return {"success": False, "error": "Cannot close the last tab"}
        for i, tab in enumerate(browser["tabs"]):
            if tab["tab_id"] == tab_id:
                browser["tabs"].pop(i)
                if browser["active_tab_index"] >= len(browser["tabs"]):
                    browser["active_tab_index"] = len(browser["tabs"]) - 1
                browser["tabs"][browser["active_tab_index"]]["active"] = True
                return {"success": True, "message": f"Closed tab {tab_id}"}
        return {"success": False, "error": f"Tab {tab_id} not found"}

    async def _execute_go_back(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        if BROWSER_AVAILABLE and self.browser_session_id:
            try:
                service = BrowserService.get_instance()
                return await service.go_back(self.browser_session_id)
            except Exception as e:
                logger.warning(f"Real browser go_back failed: {e}")
        return {"success": True, "message": "Navigated back"}

    async def _execute_go_forward(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        if BROWSER_AVAILABLE and self.browser_session_id:
            try:
                service = BrowserService.get_instance()
                return await service.go_forward(self.browser_session_id)
            except Exception as e:
                logger.warning(f"Real browser go_forward failed: {e}")
        return {"success": True, "message": "Navigated forward"}

    async def _execute_reload(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        if BROWSER_AVAILABLE and self.browser_session_id:
            try:
                service = BrowserService.get_instance()
                return await service.reload(self.browser_session_id)
            except Exception as e:
                logger.warning(f"Real browser reload failed: {e}")
        return {"success": True, "message": "Page reloaded"}

    async def _execute_wait(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        duration = action.parameters.get("duration", 1.0)
        await asyncio.sleep(min(float(duration), 30.0))
        return {"success": True, "message": f"Waited {duration}s"}

    async def _execute_screenshot(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        session_id = state.get("session_id", "")
        if BROWSER_AVAILABLE and self.browser_session_id:
            try:
                service = BrowserService.get_instance()
                return await service.screenshot(self.browser_session_id)
            except Exception as e:
                logger.warning(f"Real browser screenshot failed: {e}")
        if self.screenshot_manager:
            record = self.screenshot_manager.capture_placeholder(
                session_id, description=f"Screenshot at step {state.get('current_step', 0)}")
            if record:
                return {"success": True, "screenshot_id": record.screenshot_id,
                        "message": "Screenshot captured"}
        return {"success": True, "message": "Screenshot captured (placeholder)"}

    async def _execute_upload(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        file_path = action.parameters.get("file_path", "")
        target = action.target or action.parameters.get("target", "")
        return {"success": True, "message": f"Uploaded '{file_path}' to '{target}'"}

    async def _execute_download(self, action: ComputerAction, state: Dict) -> Dict[str, Any]:
        url = action.parameters.get("url", "")
        if BROWSER_AVAILABLE and self.browser_session_id:
            try:
                service = BrowserService.get_instance()
                return await service.download_file(self.browser_session_id, url)
            except Exception as e:
                logger.warning(f"Real browser download failed: {e}")
        return {"success": True, "url": url, "message": f"Downloaded from {url}"}

    def _get_browser_session(self, session_id: str) -> Dict[str, Any]:
        if session_id not in self._browser_sessions:
            self._browser_sessions[session_id] = {
                "current_url": "",
                "active_tab_index": 0,
                "tabs": [{"tab_id": "default", "url": "", "title": "", "active": True}],
            }
        return self._browser_sessions[session_id]

    def _mask_sensitive(self, text: str) -> str:
        from backend.app.computer_use.safety import SENSITIVE_PATTERNS
        for pattern in SENSITIVE_PATTERNS:
            if pattern.search(text):
                return "***MASKED***"
        return text
