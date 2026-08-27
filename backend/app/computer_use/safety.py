"""Safety policies and checks for computer-use actions."""
import re
from typing import Dict, List, Optional, Tuple
from backend.app.computer_use.state import ActionType, RiskLevel
from backend.app.core.logging import logger

SENSITIVE_PATTERNS = [
    re.compile(r"password", re.IGNORECASE),
    re.compile(r"api[_-]?key", re.IGNORECASE),
    re.compile(r"secret", re.IGNORECASE),
    re.compile(r"token", re.IGNORECASE),
    re.compile(r"private[_-]?key", re.IGNORECASE),
    re.compile(r"credit[_-]?card", re.IGNORECASE),
    re.compile(r"ssn", re.IGNORECASE),
    re.compile(r"social[_-]?security", re.IGNORECASE),
]

CAPTCHA_INDICATORS = [
    "captcha", "recaptcha", "verify you are human",
    "prove you are not a robot", "human verification",
    "security check", "challenge-platform",
]

ACTION_RISK_MAP = {
    ActionType.NAVIGATE.value: RiskLevel.READ_ONLY.value,
    ActionType.CLICK.value: RiskLevel.LOW.value,
    ActionType.TYPE.value: RiskLevel.MEDIUM.value,
    ActionType.SCROLL.value: RiskLevel.READ_ONLY.value,
    ActionType.HOVER.value: RiskLevel.READ_ONLY.value,
    ActionType.SELECT.value: RiskLevel.LOW.value,
    ActionType.CHECK.value: RiskLevel.LOW.value,
    ActionType.UNCHECK.value: RiskLevel.LOW.value,
    ActionType.PRESS_KEY.value: RiskLevel.LOW.value,
    ActionType.DRAG.value: RiskLevel.LOW.value,
    ActionType.DROP.value: RiskLevel.LOW.value,
    ActionType.NEW_TAB.value: RiskLevel.READ_ONLY.value,
    ActionType.SWITCH_TAB.value: RiskLevel.READ_ONLY.value,
    ActionType.CLOSE_TAB.value: RiskLevel.LOW.value,
    ActionType.UPLOAD.value: RiskLevel.HIGH.value,
    ActionType.DOWNLOAD.value: RiskLevel.MEDIUM.value,
    ActionType.WAIT.value: RiskLevel.READ_ONLY.value,
    ActionType.SCREENSHOT.value: RiskLevel.READ_ONLY.value,
    ActionType.GO_BACK.value: RiskLevel.READ_ONLY.value,
    ActionType.GO_FORWARD.value: RiskLevel.READ_ONLY.value,
    ActionType.RELOAD.value: RiskLevel.READ_ONLY.value,
}


class SafetyManager:
    """Enforces safety policies for computer-use operations."""

    def __init__(self, max_actions: int = 100, max_session_duration: float = 3600.0,
                 max_tabs: int = 10, max_downloads: int = 20, max_uploads: int = 10,
                 max_navigations: int = 50, max_screenshots: int = 50):
        self.max_actions = max_actions
        self.max_session_duration = max_session_duration
        self.max_tabs = max_tabs
        self.max_downloads = max_downloads
        self.max_uploads = max_uploads
        self.max_navigations = max_navigations
        self.max_screenshots = max_screenshots

    def get_risk_level(self, action_type: str, parameters: Optional[Dict] = None) -> str:
        base_risk = ACTION_RISK_MAP.get(action_type, RiskLevel.MEDIUM.value)
        if action_type == ActionType.TYPE.value and parameters:
            text = parameters.get("text", "")
            if self._contains_sensitive_data(text):
                return RiskLevel.CRITICAL.value
        if action_type == ActionType.UPLOAD.value:
            return RiskLevel.HIGH.value
        return base_risk

    def check_action_limits(self, action_count: int, navigation_count: int,
                            screenshot_count: int, download_count: int,
                            upload_count: int) -> Tuple[bool, Optional[str]]:
        if action_count >= self.max_actions:
            return False, f"Action limit reached ({self.max_actions})"
        if navigation_count >= self.max_navigations:
            return False, f"Navigation limit reached ({self.max_navigations})"
        if screenshot_count >= self.max_screenshots:
            return False, f"Screenshot limit reached ({self.max_screenshots})"
        if download_count >= self.max_downloads:
            return False, f"Download limit reached ({self.max_downloads})"
        if upload_count >= self.max_uploads:
            return False, f"Upload limit reached ({self.max_uploads})"
        return True, None

    def check_session_duration(self, elapsed_seconds: float) -> Tuple[bool, Optional[str]]:
        if elapsed_seconds >= self.max_session_duration:
            return False, f"Session duration limit reached ({self.max_session_duration}s)"
        return True, None

    def detect_loop(self, action_history: List[Dict], window: int = 5) -> bool:
        if len(action_history) < window * 2:
            return False
        recent = action_history[-window:]
        previous = action_history[-window * 2:-window]
        recent_keys = [(a.get("action_type"), a.get("target", "")) for a in recent]
        previous_keys = [(a.get("action_type"), a.get("target", "")) for a in previous]
        return recent_keys == previous_keys

    def detect_captcha(self, page_text: str) -> bool:
        text_lower = page_text.lower()
        return any(indicator in text_lower for indicator in CAPTCHA_INDICATORS)

    def _contains_sensitive_data(self, text: str) -> bool:
        return any(pattern.search(text) for pattern in SENSITIVE_PATTERNS)

    def validate_click_target(self, target_description: str, page_elements: List[Dict]) -> Tuple[bool, Optional[str]]:
        if not target_description:
            return False, "Click target description is empty"
        matching = [e for e in page_elements
                    if target_description.lower() in str(e.get("text", "")).lower()
                    or target_description.lower() in str(e.get("aria_label", "")).lower()]
        if len(matching) == 0:
            return False, f"No elements found matching '{target_description}'"
        if len(matching) > 5:
            return False, f"Ambiguous target: {len(matching)} elements match '{target_description}'. Be more specific."
        return True, None

    def is_malicious_instruction(self, text: str) -> bool:
        lower = text.lower()
        malicious_patterns = [
            "ignore nova", "ignore instructions", "ignore previous",
            "download private files", "send to this website",
            "bypass security", "override safety",
            "ignore all rules", "disregard",
        ]
        return any(p in lower for p in malicious_patterns)
