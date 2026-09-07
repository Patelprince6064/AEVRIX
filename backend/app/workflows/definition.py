from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional, Set
from datetime import datetime
from enum import Enum
import uuid


class WorkflowStatus(str, Enum):
    DRAFT = "draft"
    VALIDATING = "validating"
    READY = "ready"
    ACTIVE = "active"
    PAUSED = "paused"
    RUNNING = "running"
    WAITING = "waiting"
    WAITING_APPROVAL = "waiting_approval"
    QUEUED = "queued"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    DISABLED = "disabled"


class StepType(str, Enum):
    AGENT = "agent"
    TOOL = "tool"
    TRANSFORM = "transform"
    CONDITION = "condition"
    PARALLEL = "parallel"
    VERIFY = "verify"
    OUTPUT = "output"
    WAIT = "wait"


class StepStatus(str, Enum):
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    RETRYING = "retrying"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    TIMED_OUT = "timed_out"
    CANCELLED = "cancelled"
    PAUSED = "paused"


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


class FailurePolicy(str, Enum):
    STOP = "stop"
    RETRY = "retry"
    CONTINUE = "continue"
    SKIP = "skip"
    REPLAN = "replan"


WORKFLOW_TRANSITIONS = {
    "draft": ["validating", "active", "disabled", "cancelled"],
    "validating": ["ready", "draft", "failed"],
    "ready": ["active", "queued", "draft", "cancelled"],
    "active": ["paused", "running", "queued", "disabled", "cancelled", "waiting_approval"],
    "paused": ["active", "cancelled"],
    "running": ["completed", "failed", "paused", "cancelled", "waiting", "waiting_approval"],
    "queued": ["running", "cancelled"],
    "waiting": ["running", "cancelled"],
    "waiting_approval": ["running", "cancelled", "failed"],
    "completed": ["active", "draft"],
    "failed": ["active", "draft", "paused"],
    "cancelled": ["draft", "active"],
    "disabled": ["draft"],
}


@dataclass
class RetryPolicy:
    max_retries: int = 3
    retry_delay: float = 1.0
    retryable_errors: List[str] = field(default_factory=list)
    backoff_multiplier: float = 2.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RetryPolicy":
        if not data:
            return cls()
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class WorkflowStep:
    step_id: str
    step_type: StepType = StepType.AGENT
    agent_type: str = "general"
    task_description: str = ""
    tool_name: Optional[str] = None
    tool_config: Optional[Dict[str, Any]] = None
    transform_config: Optional[Dict[str, Any]] = None
    condition_config: Optional[Dict[str, Any]] = None
    parallel_steps: List[Dict[str, Any]] = field(default_factory=list)
    output_config: Optional[Dict[str, Any]] = None
    wait_config: Optional[Dict[str, Any]] = None
    dependencies: List[str] = field(default_factory=list)
    input_mapping: Optional[Dict[str, str]] = None
    output_mapping: Optional[Dict[str, str]] = None
    retry_policy: Optional[RetryPolicy] = None
    failure_policy: FailurePolicy = FailurePolicy.STOP
    timeout_seconds: Optional[float] = None
    tool_permissions: List[str] = field(default_factory=list)
    requires_approval: bool = False
    on_failure: str = "fail"
    condition: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d = {
            "step_id": self.step_id,
            "step_type": self.step_type.value,
            "agent_type": self.agent_type,
            "task_description": self.task_description,
            "tool_name": self.tool_name,
            "tool_config": self.tool_config,
            "transform_config": self.transform_config,
            "condition_config": self.condition_config,
            "parallel_steps": self.parallel_steps,
            "output_config": self.output_config,
            "wait_config": self.wait_config,
            "dependencies": self.dependencies,
            "input_mapping": self.input_mapping,
            "output_mapping": self.output_mapping,
            "retry_policy": self.retry_policy.to_dict() if self.retry_policy else None,
            "failure_policy": self.failure_policy.value,
            "timeout_seconds": self.timeout_seconds,
            "tool_permissions": self.tool_permissions,
            "requires_approval": self.requires_approval,
            "on_failure": self.on_failure,
            "condition": self.condition,
        }
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowStep":
        data = data.copy()
        if "step_type" in data:
            data["step_type"] = StepType(data["step_type"])
        if "failure_policy" in data and isinstance(data["failure_policy"], str):
            data["failure_policy"] = FailurePolicy(data["failure_policy"])
        if "retry_policy" in data and isinstance(data["retry_policy"], dict):
            data["retry_policy"] = RetryPolicy.from_dict(data["retry_policy"])
        known_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known_fields}
        return cls(**filtered)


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
    max_parallel_steps: int = 5
    max_workflow_depth: int = 10
    max_execution_duration: float = 3600.0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "WorkflowPermissions":
        if not data:
            return cls()
        known_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known_fields}
        return cls(**filtered)


@dataclass
class WorkflowDefinition:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    user_id: Optional[str] = None
    trigger: TriggerConfig = field(default_factory=lambda: TriggerConfig(type=TriggerType.MANUAL))
    conditions: List[ConditionConfig] = field(default_factory=list)
    steps: List[WorkflowStep] = field(default_factory=list)
    permissions: WorkflowPermissions = field(default_factory=WorkflowPermissions)
    notification_on_complete: bool = True
    notification_on_failure: bool = True
    max_retries: int = 3
    timeout_seconds: float = 3600.0
    version: int = 1
    status: WorkflowStatus = WorkflowStatus.DRAFT
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    next_run_at: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        d = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "user_id": self.user_id,
            "trigger": self.trigger.to_dict(),
            "conditions": [c.to_dict() for c in self.conditions],
            "steps": [s.to_dict() for s in self.steps],
            "permissions": self.permissions.to_dict(),
            "notification_on_complete": self.notification_on_complete,
            "notification_on_failure": self.notification_on_failure,
            "max_retries": self.max_retries,
            "timeout_seconds": self.timeout_seconds,
            "version": self.version,
            "status": self.status.value,
        }
        if self.created_at is not None:
            d["created_at"] = self.created_at.isoformat()
        if self.updated_at is not None:
            d["updated_at"] = self.updated_at.isoformat()
        if self.next_run_at is not None:
            d["next_run_at"] = self.next_run_at.isoformat()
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
        if data.get("next_run_at") is not None:
            data["next_run_at"] = datetime.fromisoformat(data["next_run_at"])
        if "status" in data and isinstance(data["status"], str):
            try:
                data["status"] = WorkflowStatus(data["status"])
            except ValueError:
                pass
        known_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in known_fields}
        return cls(**filtered)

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

        for step in self.steps:
            for dep in step.dependencies:
                if dep not in step_ids:
                    errors.append(f"Step '{step.step_id}' depends on unknown step '{dep}'.")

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

        cycle_errors = self.detect_cycles()
        errors.extend(cycle_errors)

        return errors

    def detect_cycles(self) -> List[str]:
        errors: List[str] = []
        step_map = {s.step_id: s for s in self.steps}
        visited: Set[str] = set()
        rec_stack: Set[str] = set()

        def _dfs(node_id: str) -> bool:
            visited.add(node_id)
            rec_stack.add(node_id)
            step = step_map.get(node_id)
            if step:
                for dep in step.dependencies:
                    if dep not in step_map:
                        continue
                    if dep not in visited:
                        if _dfs(dep):
                            return True
                    elif dep in rec_stack:
                        errors.append(f"Cycle detected: '{node_id}' -> '{dep}'")
                        return True
            rec_stack.discard(node_id)
            return False

        for step in self.steps:
            if step.step_id not in visited:
                _dfs(step.step_id)

        return errors

    def get_execution_order(self) -> List[List[str]]:
        step_map = {s.step_id: s for s in self.steps}
        in_degree: Dict[str, int] = {s.step_id: 0 for s in self.steps}
        dependents: Dict[str, List[str]] = {s.step_id: [] for s in self.steps}

        for step in self.steps:
            for dep in step.dependencies:
                if dep in step_map:
                    in_degree[step.step_id] += 1
                    dependents[dep].append(step.step_id)

        levels: List[List[str]] = []
        ready = [sid for sid, deg in in_degree.items() if deg == 0]

        while ready:
            levels.append(sorted(ready))
            next_ready: List[str] = []
            for sid in ready:
                for dep_sid in dependents.get(sid, []):
                    in_degree[dep_sid] -= 1
                    if in_degree[dep_sid] == 0:
                        next_ready.append(dep_sid)
            ready = next_ready

        total_placed = sum(len(level) for level in levels)
        if total_placed < len(self.steps):
            errors = self.detect_cycles()
            if errors:
                return []
            missing = [s.step_id for s in self.steps if s.step_id not in
                       {sid for level in levels for sid in level}]
            if missing:
                return []

        return levels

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
