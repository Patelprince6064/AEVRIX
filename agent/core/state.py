"""Agent State representation for AEVRIX Agent execution tracking."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from agent.core.action import Action
from agent.core.observation import Observation
from agent.core.planner import Plan
from agent.core.task import TaskStatus


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class AgentState:
    """Complete, serializable snapshot of an agent task's runtime execution state."""
    task_id: str
    conversation_id: str
    user_goal: str
    current_plan: Optional[Plan] = None
    current_step: int = 0
    completed_steps: List[Dict[str, Any]] = field(default_factory=list)
    pending_steps: List[Dict[str, Any]] = field(default_factory=list)
    observations: List[Observation] = field(default_factory=list)
    tool_results: List[Dict[str, Any]] = field(default_factory=list)
    errors: List[Dict[str, Any]] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    iteration: int = 0
    max_iterations: int = 15
    consecutive_retries: int = 0
    last_action: Optional[Action] = None
    started_at: datetime = field(default_factory=utc_now)
    updated_at: datetime = field(default_factory=utc_now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def update_status(self, new_status: TaskStatus) -> None:
        self.status = new_status
        self.updated_at = utc_now()

    def advance_iteration(self) -> None:
        self.iteration += 1
        self.current_step += 1
        self.updated_at = utc_now()

    def add_observation(self, observation: Observation) -> None:
        self.observations.append(observation)
        if observation.tool_name:
            self.tool_results.append({
                "tool_name": observation.tool_name,
                "success": observation.success,
                "output": observation.output,
                "error": observation.error,
                "step": observation.step_number,
            })
        if not observation.success and observation.error:
            self.errors.append({
                "step": observation.step_number,
                "tool_name": observation.tool_name,
                "error": observation.error,
                "time": observation.created_at.isoformat() if observation.created_at else None,
            })
        self.updated_at = utc_now()

    def get_latest_observation(self) -> Optional[Observation]:
        return self.observations[-1] if self.observations else None

    def is_terminal(self) -> bool:
        return self.status in (
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.CANCELLED,
            TaskStatus.MAX_ITERATIONS,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "conversation_id": self.conversation_id,
            "user_goal": self.user_goal,
            "current_plan": self.current_plan.to_dict() if self.current_plan else None,
            "current_step": self.current_step,
            "completed_steps": self.completed_steps,
            "pending_steps": self.pending_steps,
            "observations": [o.to_dict() for o in self.observations],
            "tool_results": self.tool_results,
            "errors": self.errors,
            "status": self.status.value if isinstance(self.status, TaskStatus) else str(self.status),
            "iteration": self.iteration,
            "max_iterations": self.max_iterations,
            "consecutive_retries": self.consecutive_retries,
            "last_action": self.last_action.to_dict() if self.last_action else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AgentState":
        status_val = data.get("status", TaskStatus.PENDING)
        status = (
            TaskStatus(status_val)
            if status_val in [s.value for s in TaskStatus]
            else TaskStatus.PENDING
        )
        plan_data = data.get("current_plan")
        current_plan = Plan.from_dict(plan_data) if plan_data else None

        observations_data = data.get("observations", [])
        observations = [Observation.from_dict(o) for o in observations_data]

        last_action_data = data.get("last_action")
        last_action = Action.from_dict(last_action_data) if last_action_data else None

        started_at = (
            datetime.fromisoformat(data["started_at"])
            if data.get("started_at")
            else utc_now()
        )
        updated_at = (
            datetime.fromisoformat(data["updated_at"])
            if data.get("updated_at")
            else utc_now()
        )

        return cls(
            task_id=data.get("task_id", ""),
            conversation_id=data.get("conversation_id", ""),
            user_goal=data.get("user_goal", ""),
            current_plan=current_plan,
            current_step=data.get("current_step", 0),
            completed_steps=data.get("completed_steps", []),
            pending_steps=data.get("pending_steps", []),
            observations=observations,
            tool_results=data.get("tool_results", []),
            errors=data.get("errors", []),
            status=status,
            iteration=data.get("iteration", 0),
            max_iterations=data.get("max_iterations", 15),
            consecutive_retries=data.get("consecutive_retries", 0),
            last_action=last_action,
            started_at=started_at,
            updated_at=updated_at,
            metadata=data.get("metadata", {}),
        )
