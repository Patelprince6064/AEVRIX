"""Tool execution context containing metadata, environment, and permissions."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ToolContext:
    """Carries execution state and environmental context to tools."""
    user_id: Optional[str] = "default_user"
    project_id: Optional[str] = None
    conversation_id: Optional[str] = None
    message_id: Optional[str] = None
    request_id: Optional[str] = None
    permissions: List[str] = field(default_factory=lambda: ["SAFE"])
    environment: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    memory_service: Optional[Any] = None
    memory_manager: Optional[Any] = None

