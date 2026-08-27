"""Pydantic schemas for Multi-Agent Orchestration."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class TaskCreateRequest(BaseModel):
    """Schema for creating an orchestrated task."""
    message: str = Field(..., min_length=1)
    conversation_id: Optional[str] = None
    priority: str = Field(default="normal")


class SubTaskResponse(BaseModel):
    """Schema for subtask details."""
    id: str
    agent_type: str
    task_description: str
    status: str
    priority: str
    retry_count: int
    error: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TaskDependencyResponse(BaseModel):
    """Schema for task dependency edge."""
    task_id: str
    depends_on_task_id: str


class TaskTreeResponse(BaseModel):
    """Schema for hierarchical task tree."""
    task_id: str
    status: str
    children: List[Dict[str, Any]]


class TaskTimelineEntry(BaseModel):
    """Schema for a single event in a task timeline."""
    timestamp: datetime
    event_type: str
    description: str
    agent_type: Optional[str] = None
    status: Optional[str] = None


class TaskDetailResponse(BaseModel):
    """Schema for full task detail with subtasks."""
    id: str
    user_goal: str
    status: str
    priority: str
    subtasks: List[SubTaskResponse]
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TaskStatusResponse(BaseModel):
    """Schema for task status summary."""
    id: str
    status: str
    progress: float = 0.0
    subtask_count: int = 0
    completed_count: int = 0
    failed_count: int = 0


class ApprovalResponse(BaseModel):
    """Schema for approval request details."""
    id: str
    task_id: str
    agent_type: Optional[str]
    action: str
    reason: Optional[str]
    risk_level: str
    status: str
    created_at: datetime
    expires_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ApprovalActionRequest(BaseModel):
    """Schema for approving or rejecting an approval request."""
    action: str = Field(..., pattern="^(approve|reject)$")


class CancelTaskResponse(BaseModel):
    """Schema for task cancellation result."""
    task_id: str
    success: bool
    message: str


class AgentResultResponse(BaseModel):
    """Schema for agent execution result."""
    status: str
    summary: str
    data: Dict[str, Any] = {}
    artifacts: List[Dict[str, Any]] = []
    warnings: List[str] = []
    errors: List[str] = []
