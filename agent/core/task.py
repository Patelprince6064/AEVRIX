"""Agent Task representation for AEVRIX Agent."""
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


def generate_task_id() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


class TaskStatus(str, Enum):
    """Lifecycle statuses for an AgentTask and AgentState."""
    PENDING = "pending"
    PLANNING = "planning"
    EXECUTING = "executing"
    OBSERVING = "observing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    MAX_ITERATIONS = "max_iterations"
    WAITING_FOR_APPROVAL = "waiting_for_approval"


@dataclass
class AgentTask:
    """Explicit Task entity representing a discrete user goal and execution scope."""
    user_goal: str
    conversation_id: str
    id: str = field(default_factory=generate_task_id)
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = field(default_factory=utc_now)
    completed_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def mark_completed(self) -> None:
        self.status = TaskStatus.COMPLETED
        self.completed_at = utc_now()

    def mark_failed(self) -> None:
        self.status = TaskStatus.FAILED
        self.completed_at = utc_now()

    def mark_cancelled(self) -> None:
        self.status = TaskStatus.CANCELLED
        self.completed_at = utc_now()

    def mark_max_iterations(self) -> None:
        self.status = TaskStatus.MAX_ITERATIONS
        self.completed_at = utc_now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "conversation_id": self.conversation_id,
            "user_goal": self.user_goal,
            "status": self.status.value if isinstance(self.status, TaskStatus) else str(self.status),
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentTask":
        status_val = data.get("status", TaskStatus.PENDING)
        status = TaskStatus(status_val) if status_val in [s.value for s in TaskStatus] else TaskStatus.PENDING
        created_at = (
            datetime.fromisoformat(data["created_at"])
            if data.get("created_at")
            else utc_now()
        )
        completed_at = (
            datetime.fromisoformat(data["completed_at"])
            if data.get("completed_at")
            else None
        )
        return cls(
            id=data.get("id") or generate_task_id(),
            conversation_id=data.get("conversation_id", ""),
            user_goal=data.get("user_goal", ""),
            status=status,
            created_at=created_at,
            completed_at=completed_at,
            metadata=data.get("metadata", {}),
        )
