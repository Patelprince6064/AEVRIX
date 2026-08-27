from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class TriggerSchema(BaseModel):
    type: str = "manual"
    schedule_frequency: Optional[str] = None
    schedule_time: Optional[str] = None
    schedule_day: Optional[str] = None
    schedule_interval_minutes: Optional[int] = None
    timezone: str = "UTC"
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    max_executions: Optional[int] = None
    allowed_hours_start: Optional[int] = None
    allowed_hours_end: Optional[int] = None


class ConditionSchema(BaseModel):
    condition_type: str
    target: str = ""
    value: Any = None
    operator: Optional[str] = None
    debounce_minutes: int = 30
    check_interval_minutes: int = 15


class WorkflowStepSchema(BaseModel):
    step_id: str
    agent_type: str = "general"
    task_description: str
    tool_permissions: List[str] = []
    requires_approval: bool = False
    timeout_seconds: Optional[float] = None
    on_failure: str = "fail"


class PermissionsSchema(BaseModel):
    allowed_tools: List[str] = ["web_search", "file_read", "python_execute"]
    denied_tools: List[str] = ["file_delete", "external_publish"]
    requires_approval_for: List[str] = ["external_publish", "email_send", "file_delete"]
    max_model_calls: int = 50
    max_tool_calls: int = 30


class WorkflowCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    trigger: TriggerSchema = TriggerSchema()
    conditions: List[ConditionSchema] = []
    steps: List[WorkflowStepSchema]
    permissions: PermissionsSchema = PermissionsSchema()
    notification_on_complete: bool = True
    notification_on_failure: bool = True
    max_retries: int = 3
    timeout_seconds: float = 3600.0


class WorkflowUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    trigger: Optional[TriggerSchema] = None
    conditions: Optional[List[ConditionSchema]] = None
    steps: Optional[List[WorkflowStepSchema]] = None
    permissions: Optional[PermissionsSchema] = None
    notification_on_complete: Optional[bool] = None
    notification_on_failure: Optional[bool] = None
    max_retries: Optional[int] = None
    timeout_seconds: Optional[float] = None


class WorkflowResponse(BaseModel):
    id: str
    name: str
    description: str
    status: str
    timezone: str
    trigger: Dict[str, Any]
    conditions: List[Dict[str, Any]]
    steps: List[Dict[str, Any]]
    permissions: Dict[str, Any]
    version: int
    next_run_at: Optional[str] = None
    last_run_at: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ExecutionResponse(BaseModel):
    id: str
    workflow_id: str
    status: str
    trigger_type: str
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None


class ExecutionDetailResponse(BaseModel):
    id: str
    workflow_id: str
    status: str
    trigger_type: str
    steps: List[Dict[str, Any]]
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error: Optional[str] = None
