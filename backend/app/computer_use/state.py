"""Computer use session state and enums."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class SessionStatus(str, Enum):
    CREATED = "created"
    INITIALIZING = "initializing"
    READY = "ready"
    RUNNING = "running"
    WAITING_APPROVAL = "waiting_approval"
    PAUSED = "paused"
    VERIFYING = "verifying"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TERMINATED = "terminated"


class ActionType(str, Enum):
    CLICK = "click"
    TYPE = "type"
    SCROLL = "scroll"
    HOVER = "hover"
    SELECT = "select"
    CHECK = "check"
    UNCHECK = "uncheck"
    PRESS_KEY = "press_key"
    DRAG = "drag"
    DROP = "drop"
    NAVIGATE = "navigate"
    NEW_TAB = "new_tab"
    SWITCH_TAB = "switch_tab"
    CLOSE_TAB = "close_tab"
    UPLOAD = "upload"
    DOWNLOAD = "download"
    WAIT = "wait"
    SCREENSHOT = "screenshot"
    GO_BACK = "go_back"
    GO_FORWARD = "go_forward"
    RELOAD = "reload"


class ObservationType(str, Enum):
    SCREENSHOT = "screenshot"
    DOM = "dom"
    ACCESSIBILITY_TREE = "accessibility_tree"
    PAGE_TEXT = "page_text"
    URL = "url"
    ACTIVE_ELEMENT = "active_element"
    WINDOW_STATE = "window_state"


class RiskLevel(str, Enum):
    READ_ONLY = "read_only"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TabInfo:
    def __init__(self, tab_id: str, url: str = "", title: str = "", active: bool = False):
        self.tab_id = tab_id
        self.url = url
        self.title = title
        self.active = active

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tab_id": self.tab_id,
            "url": self.url,
            "title": self.title,
            "active": self.active,
        }


@dataclass
class ComputerAction:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    action_type: str = ""
    target: str = ""
    parameters: Dict[str, Any] = field(default_factory=dict)
    risk_level: str = "read_only"
    status: str = "pending"
    error: Optional[str] = None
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
            "error": self.error,
            "created_at": self.created_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


@dataclass
class Observation:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    observation_type: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    reference: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "observation_type": self.observation_type,
            "data": self.data,
            "reference": self.reference,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class ComputerSessionState:
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    task_id: Optional[str] = None
    workflow_id: Optional[str] = None
    environment_id: Optional[str] = None
    status: SessionStatus = SessionStatus.CREATED
    current_url: str = ""
    active_tab_id: str = ""
    tabs: List[TabInfo] = field(default_factory=list)
    active_application: str = ""
    current_step: int = 0
    action_count: int = 0
    screenshot_count: int = 0
    navigation_count: int = 0
    download_count: int = 0
    upload_count: int = 0
    last_observation: Optional[Observation] = None
    last_action: Optional[ComputerAction] = None
    action_history: List[Dict[str, Any]] = field(default_factory=list)
    workflow_state: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))
    started_at: Optional[datetime] = None
    last_activity_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    error: Optional[str] = None

    def record_action(self, action: ComputerAction) -> None:
        self.action_count += 1
        self.last_action = action
        self.action_history.append(action.to_dict())
        self.last_activity_at = datetime.now(tz=timezone.utc)

    def record_observation(self, obs: Observation) -> None:
        self.last_observation = obs
        self.last_activity_at = datetime.now(tz=timezone.utc)

    def increment_screenshot(self) -> int:
        self.screenshot_count += 1
        return self.screenshot_count

    def increment_navigation(self) -> int:
        self.navigation_count += 1
        return self.navigation_count

    def increment_download(self) -> int:
        self.download_count += 1
        return self.download_count

    def increment_upload(self) -> int:
        self.upload_count += 1
        return self.upload_count

    def advance_step(self) -> int:
        self.current_step += 1
        return self.current_step

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "user_id": self.user_id,
            "task_id": self.task_id,
            "workflow_id": self.workflow_id,
            "environment_id": self.environment_id,
            "status": self.status.value if isinstance(self.status, SessionStatus) else self.status,
            "current_url": self.current_url,
            "active_tab_id": self.active_tab_id,
            "tabs": [t.to_dict() for t in self.tabs],
            "active_application": self.active_application,
            "current_step": self.current_step,
            "action_count": self.action_count,
            "screenshot_count": self.screenshot_count,
            "navigation_count": self.navigation_count,
            "download_count": self.download_count,
            "upload_count": self.upload_count,
            "last_action": self.last_action.to_dict() if self.last_action else None,
            "action_history": self.action_history,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "last_activity_at": self.last_activity_at.isoformat() if self.last_activity_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "error": self.error,
        }
