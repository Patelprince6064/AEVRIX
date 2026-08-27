"""Pydantic schemas for Computer Use API."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class ComputerSessionCreateRequest(BaseModel):
    task_id: Optional[str] = None
    workflow_id: Optional[str] = None
    allowed_domains: Optional[List[str]] = None
    blocked_domains: Optional[List[str]] = None
    requires_approval_for: Optional[List[str]] = None
    dry_run: bool = False


class ComputerSessionResponse(BaseModel):
    session_id: str
    user_id: str
    task_id: Optional[str] = None
    workflow_id: Optional[str] = None
    environment_id: Optional[str] = None
    status: str
    current_url: str = ""
    active_application: str = ""
    tabs: List[Dict[str, Any]] = []
    current_step: int = 0
    action_count: int = 0
    screenshot_count: int = 0
    navigation_count: int = 0
    download_count: int = 0
    upload_count: int = 0
    created_at: str
    started_at: Optional[str] = None
    last_activity_at: Optional[str] = None
    ended_at: Optional[str] = None
    error: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ComputerActionRequest(BaseModel):
    action_type: str = Field(..., min_length=1)
    target: str = ""
    parameters: Dict[str, Any] = Field(default_factory=dict)


class ComputerActionResponse(BaseModel):
    id: str
    action_type: str
    target: str
    parameters: Dict[str, Any] = {}
    risk_level: str = "read_only"
    status: str
    error: Optional[str] = None
    created_at: str
    completed_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ComputerGoalRequest(BaseModel):
    goal: str = Field(..., min_length=1)
    context: Optional[Dict[str, Any]] = None


class ComputerApprovalResponse(BaseModel):
    id: str
    session_id: str
    action_id: Optional[str] = None
    status: str
    action_type: Optional[str] = None
    description: str = ""
    risk_level: str = "medium"
    created_at: str
    resolved_at: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ComputerApprovalActionRequest(BaseModel):
    action: str = Field(..., pattern="^(approve|reject)$")


class ComputerCheckpointResponse(BaseModel):
    session_id: str
    state: Dict[str, Any]
    plan: Optional[Dict[str, Any]] = None
    timestamp: str
