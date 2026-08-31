"""Event system for AEVRIX Agent loop lifecycle and streaming."""
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Optional


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class AgentEvent:
    """Event emitted during agent execution loop for real-time frontend streaming and logging."""
    type: str  # e.g., "agent_start", "planning_start", "planning_complete", "agent_step_start", "action_selected", "tool_call_start", "tool_execution_start", "tool_execution_complete", "observation_received", "plan_updated", "retry_start", "agent_completed", "agent_failed", "agent_cancelled", "chunk", "message_complete", "error"
    task_id: Optional[str] = None
    step_number: Optional[int] = None
    content: Optional[str] = None
    plan: Optional[Dict[str, Any]] = None
    action: Optional[Dict[str, Any]] = None
    tool_call: Optional[Dict[str, Any]] = None
    tool_result: Optional[Dict[str, Any]] = None
    observation: Optional[Dict[str, Any]] = None
    error: Optional[Dict[str, Any]] = None
    status: Optional[str] = None
    timestamp: datetime = field(default_factory=utc_now)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "type": self.type,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
        if self.task_id is not None:
            data["task_id"] = self.task_id
        if self.step_number is not None:
            data["step_number"] = self.step_number
        if self.content is not None:
            data["content"] = self.content
        if self.plan is not None:
            data["plan"] = self.plan
        if self.action is not None:
            data["action"] = self.action
        if self.tool_call is not None:
            data["tool_call"] = self.tool_call
        if self.tool_result is not None:
            data["tool_result"] = self.tool_result
        if self.observation is not None:
            data["observation"] = self.observation
        if self.error is not None:
            data["error"] = self.error
        if self.status is not None:
            data["status"] = self.status
        if self.metadata:
            data["metadata"] = self.metadata
        return data

    def to_sse_string(self) -> str:
        return f"data: {json.dumps(self.to_dict())}\n\n"
