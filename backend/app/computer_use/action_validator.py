"""Action validation for computer-use sessions."""
from typing import Any, Dict, List, Optional, Tuple
from backend.app.computer_use.state import ActionType, ComputerAction, RiskLevel
from backend.app.computer_use.safety import SafetyManager
from backend.app.computer_use.permissions import ComputerUsePermissions
from backend.app.core.logging import logger


class ActionValidator:
    """Validates computer-use actions before execution."""

    def __init__(self, safety: Optional[SafetyManager] = None,
                 permissions: Optional[ComputerUsePermissions] = None):
        self.safety = safety or SafetyManager()
        self.permissions = permissions or ComputerUsePermissions()

    def validate(self, action: ComputerAction, session_state: Optional[Dict] = None,
                 page_elements: Optional[List[Dict]] = None) -> Tuple[bool, Optional[str], str]:
        if not action.action_type:
            return False, "Action type is required", RiskLevel.READ_ONLY.value
        valid_types = [t.value for t in ActionType]
        if action.action_type not in valid_types:
            return False, f"Invalid action type: {action.action_type}. Valid: {valid_types}", RiskLevel.READ_ONLY.value
        if not self.permissions.is_action_allowed(action.action_type):
            return False, f"Action '{action.action_type}' is not permitted", RiskLevel.READ_ONLY.value
        risk_level = self.safety.get_risk_level(action.action_type, action.parameters)
        if action.action_type == ActionType.CLICK.value:
            ok, err = self._validate_click(action, page_elements)
            if not ok:
                return False, err, risk_level
        elif action.action_type == ActionType.TYPE.value:
            ok, err = self._validate_type(action)
            if not ok:
                return False, err, risk_level
        elif action.action_type == ActionType.NAVIGATE.value:
            ok, err = self._validate_navigate(action)
            if not ok:
                return False, err, risk_level
        elif action.action_type == ActionType.UPLOAD.value:
            ok, err = self._validate_upload(action)
            if not ok:
                return False, err, risk_level
        elif action.action_type == ActionType.DOWNLOAD.value:
            ok, err = self._validate_download(action)
            if not ok:
                return False, err, risk_level
        elif action.action_type == ActionType.SWITCH_TAB.value:
            ok, err = self._validate_switch_tab(action, session_state)
            if not ok:
                return False, err, risk_level
        elif action.action_type == ActionType.CLOSE_TAB.value:
            ok, err = self._validate_close_tab(action, session_state)
            if not ok:
                return False, err, risk_level
        elif action.action_type == ActionType.SELECT.value:
            ok, err = self._validate_select(action)
            if not ok:
                return False, err, risk_level
        elif action.action_type == ActionType.PRESS_KEY.value:
            ok, err = self._validate_press_key(action)
            if not ok:
                return False, err, risk_level
        return True, None, risk_level

    def _validate_click(self, action: ComputerAction, page_elements: Optional[List[Dict]] = None) -> Tuple[bool, Optional[str]]:
        target = action.target or action.parameters.get("target", "")
        if not target:
            return False, "Click requires a target element"
        if page_elements:
            ok, err = self.safety.validate_click_target(target, page_elements)
            if not ok:
                return False, err
        return True, None

    def _validate_type(self, action: ComputerAction) -> Tuple[bool, Optional[str]]:
        text = action.parameters.get("text", "")
        if not text:
            return False, "Type action requires 'text' parameter"
        target = action.target or action.parameters.get("target", "")
        if not target:
            return False, "Type action requires a target input field"
        return True, None

    def _validate_navigate(self, action: ComputerAction) -> Tuple[bool, Optional[str]]:
        url = action.parameters.get("url", "")
        if not url:
            return False, "Navigate action requires 'url' parameter"
        if not self.permissions.check_domain(url):
            return False, f"Domain not allowed for URL: {url}"
        return True, None

    def _validate_upload(self, action: ComputerAction) -> Tuple[bool, Optional[str]]:
        file_path = action.parameters.get("file_path", "")
        if not file_path:
            return False, "Upload action requires 'file_path' parameter"
        return True, None

    def _validate_download(self, action: ComputerAction) -> Tuple[bool, Optional[str]]:
        url = action.parameters.get("url", "")
        if not url:
            return False, "Download action requires 'url' parameter"
        if not self.permissions.check_domain(url):
            return False, f"Domain not allowed for download: {url}"
        return True, None

    def _validate_switch_tab(self, action: ComputerAction, session_state: Optional[Dict] = None) -> Tuple[bool, Optional[str]]:
        tab_id = action.parameters.get("tab_id", "")
        if not tab_id:
            return False, "Switch tab requires 'tab_id' parameter"
        if session_state:
            tabs = session_state.get("tabs", [])
            tab_ids = [t.get("tab_id") for t in tabs]
            if tab_id not in tab_ids:
                return False, f"Tab '{tab_id}' not found in session"
        return True, None

    def _validate_close_tab(self, action: ComputerAction, session_state: Optional[Dict] = None) -> Tuple[bool, Optional[str]]:
        tab_id = action.parameters.get("tab_id", "")
        if not tab_id:
            return False, "Close tab requires 'tab_id' parameter"
        if session_state:
            tabs = session_state.get("tabs", [])
            if len(tabs) <= 1:
                return False, "Cannot close the last tab"
        return True, None

    def _validate_select(self, action: ComputerAction) -> Tuple[bool, Optional[str]]:
        value = action.parameters.get("value", "")
        if not value:
            return False, "Select action requires 'value' parameter"
        target = action.target or action.parameters.get("target", "")
        if not target:
            return False, "Select action requires a target dropdown"
        return True, None

    def _validate_press_key(self, action: ComputerAction) -> Tuple[bool, Optional[str]]:
        key = action.parameters.get("key", "")
        if not key:
            return False, "Press key action requires 'key' parameter"
        return True, None
