"""Pydantic schemas for scheduled tasks."""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TaskType(str, Enum):
    ONE_TIME = "one_time"
    RECURRING = "recurring"
    INTERVAL = "interval"
    DELAY = "delay"
    CONDITION_WATCH = "condition_watch"


class TaskStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    WAITING_APPROVAL = "waiting_approval"


class ScheduleConfig(BaseModel):
    type: str = "one_time"
    frequency: Optional[str] = None  # daily, weekly, monthly, hourly
    time: Optional[str] = None  # HH:MM
    day_of_week: Optional[str] = None  # monday, tuesday, etc.
    day_of_month: Optional[int] = None
    interval_seconds: Optional[int] = None
    delay_seconds: Optional[int] = None
    condition_config: Optional[Dict[str, Any]] = None


class ScheduledTaskCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = ""
    prompt: str = Field(..., min_length=1)
    schedule: ScheduleConfig
    timezone: str = "UTC"
    workflow_id: Optional[str] = None
    skill_id: Optional[str] = None
    agent_type: Optional[str] = None
    max_runs: Optional[int] = None
    max_retries: int = 3
    timeout_seconds: float = 300.0
    expires_at: Optional[datetime] = None


class ScheduledTaskUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    prompt: Optional[str] = None
    schedule: Optional[ScheduleConfig] = None
    timezone: Optional[str] = None
    workflow_id: Optional[str] = None
    skill_id: Optional[str] = None
    agent_type: Optional[str] = None
    enabled: Optional[bool] = None
    max_runs: Optional[int] = None
    max_retries: Optional[int] = None
    timeout_seconds: Optional[float] = None
    expires_at: Optional[datetime] = None


class ScheduledTaskResponse(BaseModel):
    id: str
    user_id: str
    name: str
    description: str
    task_type: str
    schedule: Dict[str, Any]
    timezone: str
    prompt: str
    workflow_id: Optional[str]
    skill_id: Optional[str]
    agent_type: Optional[str]
    status: str
    enabled: bool
    next_run_at: Optional[str]
    last_run_at: Optional[str]
    last_run_status: Optional[str]
    run_count: int
    max_runs: Optional[int]
    max_retries: int
    timeout_seconds: float
    created_at: str
    updated_at: str
    expires_at: Optional[str]


class TaskExecutionResponse(BaseModel):
    id: str
    task_id: str
    scheduled_for: str
    started_at: Optional[str]
    completed_at: Optional[str]
    status: str
    result_summary: Optional[str]
    error_message: Optional[str]
    duration_ms: Optional[float]


class ScheduledTaskListResponse(BaseModel):
    tasks: List[ScheduledTaskResponse]
    total: int


class TaskExecutionListResponse(BaseModel):
    executions: List[TaskExecutionResponse]
    total: int
