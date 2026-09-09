"""Pydantic schemas for Phase 21 Mission API."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class MissionCreateRequest(BaseModel):
    objective: str = Field(..., min_length=1, max_length=5000)
    title: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = Field(None, max_length=10000)
    priority: str = Field(default="normal", pattern="^(low|normal|high|critical)$")
    deadline: Optional[datetime] = None
    max_runtime: Optional[float] = Field(None, gt=0)
    max_steps: Optional[int] = Field(None, gt=0)
    max_tool_calls: Optional[int] = Field(None, gt=0)
    metadata: Optional[Dict[str, Any]] = None


class MissionUpdateRequest(BaseModel):
    title: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = Field(None, max_length=10000)
    priority: Optional[str] = Field(None, pattern="^(low|normal|high|critical)$")
    deadline: Optional[datetime] = None
    max_runtime: Optional[float] = Field(None, gt=0)
    max_steps: Optional[int] = Field(None, gt=0)
    max_tool_calls: Optional[int] = Field(None, gt=0)
    metadata: Optional[Dict[str, Any]] = None


class MissionTaskResponse(BaseModel):
    id: str
    step_number: int
    title: str
    description: str
    status: str
    assigned_agent: Optional[str] = None
    assigned_skill: Optional[str] = None
    dependencies: List[str] = []
    verification_status: Optional[str] = None
    retry_count: int = 0
    error: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class MissionExecutionResponse(BaseModel):
    id: str
    mission_id: str
    task_id: str
    attempt_number: int
    status: str
    tool_calls_used: int = 0
    model_calls_used: int = 0
    duration_ms: Optional[float] = None
    error: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class MissionEventResponse(BaseModel):
    id: str
    mission_id: str
    task_id: Optional[str] = None
    event_type: str
    data: Dict[str, Any] = {}
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MissionCheckpointResponse(BaseModel):
    id: str
    mission_id: str
    checkpoint_number: int
    plan_version: int
    current_step: int
    mission_status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MissionResponse(BaseModel):
    id: str
    user_id: str
    title: str
    objective: str
    description: str
    status: str
    priority: str
    plan_version: int
    current_step: int
    total_steps: int
    progress: float
    created_at: datetime
    started_at: Optional[datetime] = None
    updated_at: datetime
    completed_at: Optional[datetime] = None
    paused_at: Optional[datetime] = None
    failed_at: Optional[datetime] = None
    cancelled_at: Optional[datetime] = None
    deadline: Optional[datetime] = None
    max_runtime: float
    max_steps: int
    max_tool_calls: int
    max_model_calls: int
    total_tool_calls: int
    total_model_calls: int
    total_subagents: int
    replan_count: int
    retry_count: int
    error: Optional[str] = None
    summary: Dict[str, Any] = {}

    model_config = ConfigDict(from_attributes=True)


class MissionDetailResponse(MissionResponse):
    tasks: List[MissionTaskResponse] = []
    recent_events: List[MissionEventResponse] = []
    plan: Dict[str, Any] = {}


class MissionListResponse(BaseModel):
    missions: List[MissionResponse]
    total: int
    limit: int
    offset: int


class MissionStatsResponse(BaseModel):
    total: int
    active: int
    completed: int
    failed: int


class MissionPlanPreviewResponse(BaseModel):
    tasks: List[Dict[str, Any]]
    total_steps: int
    version: int
