"""Browser session state, action, and observation models."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class BrowserSessionStatus(str, Enum):
    CREATED = "created"
    INITIALIZING = "initializing"
    READY = "ready"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TERMINATED = "terminated"


class BrowserActionType(str, Enum):
    NAVIGATE = "navigate"
    CLICK = "click"
    TYPE = "type"
    SELECT = "select"
    SCROLL = "scroll"
    GO_BACK = "go_back"
    GO_FORWARD = "go_forward"
    RELOAD = "reload"
    WAIT = "wait"
    SCREENSHOT = "screenshot"
    EXTRACT_TEXT = "extract_text"
    EXTRACT_ELEMENTS = "extract_elements"
    DOWNLOAD = "download"
    HOVER = "hover"
    CHECK = "check"
    UNCHECK = "uncheck"
    PRESS_KEY = "press_key"


class BrowserObservationType(str, Enum):
    PAGE_TEXT = "page_text"
    PAGE_ELEMENTS = "page_elements"
    SCREENSHOT = "screenshot"
    URL_CHANGED = "url_changed"
    PAGE_LOADED = "page_loaded"
    ERROR = "error"
    CAPTCHA_DETECTED = "captcha_detected"
    LOGIN_REQUIRED = "login_required"


class SensitiveActionType(str, Enum):
    PURCHASE = "purchase"
    PAYMENT = "payment"
    SEND_MESSAGE = "send_message"
    SEND_EMAIL = "send_email"
    DELETE_DATA = "delete_data"
    ACCOUNT_CHANGE = "account_change"
    PUBLISH = "publish"
    LEGAL_AGREEMENT = "legal_agreement"
    SECURITY_CHANGE = "security_change"
    FORM_SUBMIT = "form_submit"


SENSITIVE_ACTIONS = {
    SensitiveActionType.PURCHASE,
    SensitiveActionType.PAYMENT,
    SensitiveActionType.SEND_MESSAGE,
    SensitiveActionType.SEND_EMAIL,
    SensitiveActionType.DELETE_DATA,
    SensitiveActionType.ACCOUNT_CHANGE,
    SensitiveActionType.PUBLISH,
    SensitiveActionType.LEGAL_AGREEMENT,
    SensitiveActionType.SECURITY_CHANGE,
}


@dataclass
class BrowserAction:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    action_type: str = ""
    target: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    risk_level: str = "read_only"
    status: str = "pending"
    requires_approval: bool = False
    approval_reason: Optional[str] = None
    error: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))
    completed_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "action_type": self.action_type,
            "target": self.target,
            "parameters": self.parameters,
            "risk_level": self.risk_level,
            "status": self.status,
            "requires_approval": self.requires_approval,
            "approval_reason": self.approval_reason,
            "error": self.error,
            "result": self.result,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


@dataclass
class BrowserObservation:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    observation_type: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "observation_type": self.observation_type,
            "data": self.data,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class BrowserSession:
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    status: BrowserSessionStatus = BrowserSessionStatus.CREATED
    current_url: str = ""
    current_title: str = ""
    page_summary: str = ""
    action_count: int = 0
    navigation_count: int = 0
    screenshot_count: int = 0
    download_count: int = 0
    actions: List[Dict[str, Any]] = field(default_factory=list)
    observations: List[Dict[str, Any]] = field(default_factory=list)
    downloads: List[Dict[str, Any]] = field(default_factory=list)
    screenshots: List[Dict[str, Any]] = field(default_factory=list)
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))
    started_at: Optional[datetime] = None
    last_activity_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None

    def record_action(self, action: BrowserAction) -> None:
        self.action_count += 1
        self.actions.append(action.to_dict())
        self.last_activity_at = datetime.now(tz=timezone.utc)

    def record_observation(self, obs: BrowserObservation) -> None:
        self.observations.append(obs.to_dict())
        self.last_activity_at = datetime.now(tz=timezone.utc)

    def increment_navigation(self) -> int:
        self.navigation_count += 1
        return self.navigation_count

    def increment_screenshot(self) -> int:
        self.screenshot_count += 1
        return self.screenshot_count

    def increment_download(self) -> int:
        self.download_count += 1
        return self.download_count

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "status": self.status.value if isinstance(self.status, BrowserSessionStatus) else self.status,
            "current_url": self.current_url,
            "current_title": self.current_title,
            "page_summary": self.page_summary,
            "action_count": self.action_count,
            "navigation_count": self.navigation_count,
            "screenshot_count": self.screenshot_count,
            "download_count": self.download_count,
            "actions": self.actions[-20:],
            "observations": self.observations[-10:],
            "downloads": self.downloads,
            "screenshots": self.screenshots[-5:],
            "error": self.error,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "last_activity_at": self.last_activity_at.isoformat() if self.last_activity_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
        }
