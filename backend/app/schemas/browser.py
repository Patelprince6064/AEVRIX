"""Pydantic schemas for Browser Agent API."""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class BrowserSessionCreateRequest(BaseModel):
    metadata: Optional[Dict[str, Any]] = None


class BrowserSessionResponse(BaseModel):
    session_id: str
    user_id: str
    status: str
    current_url: str = ""
    current_title: str = ""
    page_summary: str = ""
    action_count: int = 0
    navigation_count: int = 0
    screenshot_count: int = 0
    download_count: int = 0
    actions: List[Dict[str, Any]] = []
    observations: List[Dict[str, Any]] = []
    downloads: List[Dict[str, Any]] = []
    screenshots: List[Dict[str, Any]] = []
    error: Optional[str] = None
    metadata: Dict[str, Any] = {}
    created_at: str
    started_at: Optional[str] = None
    last_activity_at: Optional[str] = None
    ended_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class BrowserActionRequest(BaseModel):
    action_type: str = Field(..., min_length=1, description="Action: navigate, click, type, select, scroll, go_back, go_forward, reload, wait, screenshot, extract_text, extract_elements, download")
    target: str = ""
    parameters: Dict[str, Any] = Field(default_factory=dict)
    selector: Optional[str] = None


class BrowserActionResponse(BaseModel):
    id: str
    action_type: str
    target: str
    parameters: Dict[str, Any] = {}
    risk_level: str = "read_only"
    status: str
    requires_approval: bool = False
    approval_reason: Optional[str] = None
    error: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    created_at: str
    completed_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class BrowserNavigateRequest(BaseModel):
    url: str = Field(..., min_length=1)


class BrowserClickRequest(BaseModel):
    target: str = Field(..., min_length=1)
    selector: Optional[str] = None


class BrowserTypeRequest(BaseModel):
    target: str = Field(..., min_length=1)
    text: str = Field(..., min_length=1)
    selector: Optional[str] = None
    clear: bool = True


class BrowserSelectRequest(BaseModel):
    target: str = Field(..., min_length=1)
    value: str = Field(..., min_length=1)
    selector: Optional[str] = None


class BrowserScrollRequest(BaseModel):
    direction: str = "down"
    amount: int = 500


class BrowserWaitRequest(BaseModel):
    condition: str = "load"
    timeout: float = 10.0


class BrowserScreenshotRequest(BaseModel):
    full_page: bool = False


class BrowserDownloadRequest(BaseModel):
    url: str = Field(..., min_length=1)


class BrowserApprovalActionRequest(BaseModel):
    action: str = Field(..., pattern="^(approve|reject)$")


class BrowserObservationResponse(BaseModel):
    id: str
    observation_type: str
    data: Dict[str, Any]
    created_at: str

    model_config = ConfigDict(from_attributes=True)
