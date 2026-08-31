"""Observation model for AEVRIX Agent actions and tool results."""
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


def generate_observation_id() -> str:
    return str(uuid.uuid4())


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


class ObservationType(str, Enum):
    """Types of observations generated during execution."""
    TOOL_RESULT = "tool_result"
    FINAL_ANSWER = "final_answer"
    SYSTEM_EVENT = "system_event"
    ERROR = "error"
    PLAN_UPDATE = "plan_update"
    REPLAN = "replan"


@dataclass
class Observation:
    """Standardized record of the outcome of an action or tool execution."""
    type: ObservationType = field(default=ObservationType.TOOL_RESULT)
    id: str = field(default_factory=generate_observation_id)
    step_number: int = 1
    tool_name: Optional[str] = None
    success: bool = True
    output: Any = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=utc_now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "step_number": self.step_number,
            "type": self.type.value if isinstance(self.type, ObservationType) else str(self.type),
            "tool_name": self.tool_name,
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Observation":
        type_val = data.get("type", ObservationType.TOOL_RESULT)
        obs_type = (
            ObservationType(type_val)
            if type_val in [t.value for t in ObservationType]
            else ObservationType.TOOL_RESULT
        )
        created_at = (
            datetime.fromisoformat(data["created_at"])
            if data.get("created_at")
            else utc_now()
        )
        return cls(
            id=data.get("id") or generate_observation_id(),
            step_number=data.get("step_number", 1),
            type=obs_type,
            tool_name=data.get("tool_name"),
            success=data.get("success", True),
            output=data.get("output"),
            error=data.get("error"),
            created_at=created_at,
            metadata=data.get("metadata", {}),
        )

    def to_summary(self) -> str:
        """User-friendly summary of the observation for logging or high-level status."""
        if self.type == ObservationType.TOOL_RESULT:
            if self.success:
                out_str = str(self.output)
                if len(out_str) > 80:
                    out_str = out_str[:77] + "..."
                return f"Tool '{self.tool_name}' returned: {out_str}"
            else:
                return f"Tool '{self.tool_name}' failed: {self.error}"
        elif self.type == ObservationType.FINAL_ANSWER:
            return "Generated final response."
        elif self.type == ObservationType.REPLAN:
            return f"Replanning requested: {self.metadata.get('reason', 'Plan revised')}"
        elif self.type == ObservationType.ERROR:
            return f"Error encountered: {self.error}"
        return f"Observation: {self.type.value}"
