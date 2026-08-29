"""Action model for AEVRIX Agent normalized decisions."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional


class ActionType(str, Enum):
    """Normalized action types the agent can decide to take."""
    TOOL_CALL = "TOOL_CALL"
    FINAL_RESPONSE = "FINAL_RESPONSE"
    REPLAN = "REPLAN"
    WAIT_FOR_USER = "WAIT_FOR_USER"


@dataclass
class Action:
    """Normalized representation of an action decided by the agent's ActionSelector."""
    type: ActionType
    tool_name: Optional[str] = None
    arguments: Dict[str, Any] = field(default_factory=dict)
    content: Optional[str] = None
    reason: Optional[str] = None
    step_id: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def validate(self) -> None:
        """Validate action structural constraints."""
        if self.type == ActionType.TOOL_CALL:
            if not self.tool_name or not self.tool_name.strip():
                raise ValueError("TOOL_CALL action requires a valid non-empty 'tool_name'.")
            if not isinstance(self.arguments, dict):
                raise ValueError("TOOL_CALL action 'arguments' must be a dictionary.")

        elif self.type == ActionType.FINAL_RESPONSE:
            if self.content is None:
                raise ValueError("FINAL_RESPONSE action requires 'content'.")

        elif self.type == ActionType.REPLAN:
            if not self.reason:
                self.reason = "Dynamic replan requested based on observation."

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type.value if isinstance(self.type, ActionType) else str(self.type),
            "tool_name": self.tool_name,
            "arguments": self.arguments,
            "content": self.content,
            "reason": self.reason,
            "step_id": self.step_id,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Action":
        type_val = data.get("type", ActionType.FINAL_RESPONSE)
        action_type = (
            ActionType(type_val)
            if type_val in [t.value for t in ActionType]
            else ActionType.FINAL_RESPONSE
        )
        return cls(
            type=action_type,
            tool_name=data.get("tool_name"),
            arguments=data.get("arguments") if isinstance(data.get("arguments"), dict) else {},
            content=data.get("content"),
            reason=data.get("reason"),
            step_id=data.get("step_id"),
            metadata=data.get("metadata", {}),
        )

    def to_summary(self) -> str:
        """User-friendly summary of action without exposing private details."""
        if self.type == ActionType.TOOL_CALL:
            return f"Executing tool '{self.tool_name}'"
        elif self.type == ActionType.FINAL_RESPONSE:
            return "Synthesizing final response"
        elif self.type == ActionType.REPLAN:
            return f"Replanning: {self.reason or 'Adjusting strategy'}"
        elif self.type == ActionType.WAIT_FOR_USER:
            return "Waiting for user input"
        return f"Action: {self.type.value}"
