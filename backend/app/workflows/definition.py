from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum
import uuid


class WorkflowStatus(str, Enum):
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    RUNNING = "running"
    WAITING = "waiting"
    WAITING_APPROVAL = "waiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    DISABLED = "disabled"


class TriggerType(str, Enum):
    SCHEDULE = "schedule"
    CONDITION = "condition"
    EVENT = "event"
    MANUAL = "manual"


class ScheduleFrequency(str, Enum):
    ONE_TIME = "one_time"
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM_INTERVAL = "custom_interval"


class ExecutionStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    WAITING = "waiting"
    RETRYING = "retrying"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


WORKFLOW_TRANSITIONS = {
    "draft": ["active", "disabled", "cancelled"],
    "active": ["paused", "running", "disabled", "cancelled", "waiting_approval"],
    "paused": ["active", "cancelled"],
    "running": ["completed", "failed", "paused", "cancelled", "waiting", "waiting_approval"],
    "waiting": ["running", "cancelled"],
    "waiting_approval": ["running", "cancelled", "failed"],
    "completed": ["active", "draft"],
    "failed": ["active", "draft", "paused"],
    "cancelled": ["draft", "active"],
    "disabled": ["draft"],
}


@dataclass
class TriggerConfig:
    type: TriggerType
    schedule_frequency: Optional[ScheduleFrequency] = None
    schedule_time: Optional[str] = None
    schedule_day: Optional[str] = None
    schedule_interval_minutes: Optional[int] = None
    timezone: str = "UTC"
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    max_executions: Optional[int] = None
    allowed_hours_start: Optional[int] = None
    allowed_hours_end: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["type"] = self.type.value
        if self.schedule_frequency is not None:
            d["schedule_frequency"] = self.schedule_frequency.value
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TriggerConfig":
        data = data.copy()
        data["type"] = TriggerType(data["type"])
        if data.get("schedule_frequency") is not None:
            data["schedule_frequency"] = ScheduleFrequency(data["schedule_frequency"])
        return cls(**data)


@dataclass
class ConditionConfig:
    condition_type: str
    target: str
    value: Any
    operator: Optional[str] = None
    debounce_minutes: int = 30
    check_interval_minutes: int = 15

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConditionConfig":
        return cls(**data)


@dataclass
class WorkflowStep:
    step_id: str
    agent_type: str = "general"
    task_description: str = ""
    tool_permissions: List[str] = field(default_factory=list)
    requires_approval: bool = False
    timeout_seconds: Optional[float] = None
    on_failure: str = "fail"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowStep":
        return cls(**data)


@dataclass
class WorkflowPermissions:
    allowed_tools: List[str] = field(
        default_factory=lambda: ["web_search", "file_read", "python_execute"]
    )
    denied_tools: List[str] = field(
        default_factory=lambda: ["file_delete", "external_publish"]
    )
    requires_approval_for: List[str] = field(
        default_factory=lambda: ["external_publish", "email_send", "file_delete"]
    )
    max_model_calls: int = 50
    max_tool_calls: int = 30

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowPermissions":
        return cls(**data)


@dataclass
class WorkflowDefinition:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    trigger: TriggerConfig = field(default_factory=lambda: TriggerConfig(type=TriggerType.MANUAL))
    conditions: List[ConditionConfig] = field(default_factory=list)
    steps: List[WorkflowStep] = field(default_factory=list)
    permissions: WorkflowPermissions = field(default_factory=WorkflowPermissions)
    notification_on_complete: bool = True
    notification_on_failure: bool = True
    max_retries: int = 3
    timeout_seconds: float = 3600.0
    version: int = 1
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        d = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "trigger": self.trigger.to_dict(),
            "conditions": [c.to_dict() for c in self.conditions],
            "steps": [s.to_dict() for s in self.steps],
            "permissions": self.permissions.to_dict(),
            "notification_on_complete": self.notification_on_complete,
            "notification_on_failure": self.notification_on_failure,
            "max_retries": self.max_retries,
            "timeout_seconds": self.timeout_seconds,
            "version": self.version,
        }
        if self.created_at is not None:
            d["created_at"] = self.created_at.isoformat()
        if self.updated_at is not None:
            d["updated_at"] = self.updated_at.isoformat()
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowDefinition":
        data = data.copy()
        data["trigger"] = TriggerConfig.from_dict(data["trigger"])
        data["conditions"] = [
            ConditionConfig.from_dict(c) for c in data.get("conditions", [])
        ]
        data["steps"] = [
            WorkflowStep.from_dict(s) for s in data.get("steps", [])
        ]
        data["permissions"] = WorkflowPermissions.from_dict(data.get("permissions", {}))
        if data.get("created_at") is not None:
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        if data.get("updated_at") is not None:
            data["updated_at"] = datetime.fromisoformat(data["updated_at"])
        return cls(**data)

    def validate(self) -> List[str]:
        errors: List[str] = []

        if not self.name or not self.name.strip():
            errors.append("Workflow name must not be empty.")

        if len(self.steps) == 0:
            errors.append("Workflow must have at least 1 step.")

        if len(self.steps) > 20:
            errors.append("Workflow must not exceed 20 steps.")

        step_ids = [s.step_id for s in self.steps]
        seen_ids: set = set()
        for sid in step_ids:
            if sid in seen_ids:
                errors.append(f"Duplicate step_id found: '{sid}'.")
            seen_ids.add(sid)

        valid_trigger_types = [t.value for t in TriggerType]
        if self.trigger.type.value not in valid_trigger_types:
            errors.append(f"Invalid trigger type: '{self.trigger.type.value}'.")

        if self.trigger.type == TriggerType.SCHEDULE:
            if self.trigger.schedule_frequency is None:
                errors.append("Schedule trigger requires a schedule_frequency.")
            if self.trigger.schedule_time is None:
                errors.append("Schedule trigger requires a schedule_time (e.g. '08:00').")

        if self.trigger.type == TriggerType.CONDITION:
            if len(self.conditions) == 0:
                errors.append("Condition trigger requires at least 1 condition.")

        if self.max_retries < 0:
            errors.append("max_retries must be >= 0.")

        if self.timeout_seconds <= 0:
            errors.append("timeout_seconds must be > 0.")

        return errors

    def get_step(self, step_id: str) -> Optional[WorkflowStep]:
        for step in self.steps:
            if step.step_id == step_id:
                return step
        return None

    def has_external_side_effects(self) -> bool:
        if any(step.requires_approval for step in self.steps):
            return True
        external_tools = {"external_publish", "email_send", "file_delete", "api_call"}
        for tool in self.permissions.allowed_tools:
            if tool in external_tools:
                return True
        return False
