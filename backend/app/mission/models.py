"""Mission models, enums, and state machine for Phase 21."""
import json
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional


class MissionStatus(str, Enum):
    DRAFT = "draft"
    PLANNING = "planning"
    READY = "ready"
    RUNNING = "running"
    WAITING = "waiting"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    PAUSED = "paused"
    REPLANNING = "replanning"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    TIMED_OUT = "timed_out"


class TaskStatus(str, Enum):
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    WAITING = "waiting"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    BLOCKED = "blocked"
    CANCELLED = "cancelled"


class MissionPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


class VerificationStatus(str, Enum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


# Valid state transitions for missions
MISSION_TRANSITIONS: Dict[MissionStatus, List[MissionStatus]] = {
    MissionStatus.DRAFT: [MissionStatus.PLANNING, MissionStatus.CANCELLED],
    MissionStatus.PLANNING: [MissionStatus.READY, MissionStatus.FAILED, MissionStatus.CANCELLED],
    MissionStatus.READY: [MissionStatus.RUNNING, MissionStatus.CANCELLED],
    MissionStatus.RUNNING: [
        MissionStatus.WAITING,
        MissionStatus.WAITING_FOR_APPROVAL,
        MissionStatus.PAUSED,
        MissionStatus.REPLANNING,
        MissionStatus.COMPLETED,
        MissionStatus.FAILED,
        MissionStatus.TIMED_OUT,
    ],
    MissionStatus.WAITING: [
        MissionStatus.RUNNING,
        MissionStatus.PAUSED,
        MissionStatus.CANCELLED,
        MissionStatus.TIMED_OUT,
    ],
    MissionStatus.WAITING_FOR_APPROVAL: [
        MissionStatus.RUNNING,
        MissionStatus.PAUSED,
        MissionStatus.CANCELLED,
        MissionStatus.EXPIRED,
    ],
    MissionStatus.PAUSED: [
        MissionStatus.RUNNING,
        MissionStatus.CANCELLED,
    ],
    MissionStatus.REPLANNING: [
        MissionStatus.RUNNING,
        MissionStatus.READY,
        MissionStatus.FAILED,
    ],
    MissionStatus.COMPLETED: [],
    MissionStatus.FAILED: [MissionStatus.RUNNING],
    MissionStatus.CANCELLED: [],
    MissionStatus.EXPIRED: [],
    MissionStatus.TIMED_OUT: [MissionStatus.RUNNING],
}

# Valid state transitions for tasks
TASK_TRANSITIONS: Dict[TaskStatus, List[TaskStatus]] = {
    TaskStatus.PENDING: [TaskStatus.READY, TaskStatus.BLOCKED, TaskStatus.SKIPPED, TaskStatus.CANCELLED],
    TaskStatus.READY: [TaskStatus.RUNNING, TaskStatus.SKIPPED, TaskStatus.CANCELLED],
    TaskStatus.RUNNING: [
        TaskStatus.WAITING,
        TaskStatus.WAITING_FOR_APPROVAL,
        TaskStatus.COMPLETED,
        TaskStatus.FAILED,
    ],
    TaskStatus.WAITING: [TaskStatus.RUNNING, TaskStatus.FAILED],
    TaskStatus.WAITING_FOR_APPROVAL: [TaskStatus.RUNNING, TaskStatus.FAILED],
    TaskStatus.COMPLETED: [],
    TaskStatus.FAILED: [TaskStatus.READY],
    TaskStatus.SKIPPED: [],
    TaskStatus.BLOCKED: [TaskStatus.READY, TaskStatus.SKIPPED],
    TaskStatus.CANCELLED: [],
}


class MissionEvent:
    """Event emitted during mission execution for SSE streaming."""

    def __init__(self, event_type: str, data: Optional[Dict[str, Any]] = None):
        self.type = event_type
        self.data = data or {}
        self.timestamp = datetime.now(tz=timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "timestamp": self.timestamp.isoformat(),
            **self.data,
        }

    def to_sse(self) -> str:
        return f"data: {json.dumps(self.to_dict())}\n\n"


class MissionPlan:
    """Structured mission plan with tasks and dependencies."""

    def __init__(
        self,
        tasks: Optional[List[Dict[str, Any]]] = None,
        version: int = 1,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.tasks = tasks or []
        self.version = version
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tasks": self.tasks,
            "version": self.version,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MissionPlan":
        return cls(
            tasks=data.get("tasks", []),
            version=data.get("version", 1),
            metadata=data.get("metadata", {}),
        )

    def get_ready_tasks(self, completed_task_ids: List[str]) -> List[Dict[str, Any]]:
        """Get tasks whose dependencies are all satisfied."""
        ready = []
        for task in self.tasks:
            if task.get("status") not in ("pending", "ready"):
                continue
            deps = task.get("dependencies", [])
            if all(dep in completed_task_ids for dep in deps):
                ready.append(task)
        return ready

    def get_task_by_id(self, task_id: str) -> Optional[Dict[str, Any]]:
        for task in self.tasks:
            if task.get("id") == task_id:
                return task
        return None
