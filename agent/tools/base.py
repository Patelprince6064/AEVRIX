"""Base Tool abstract class."""
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, Optional

from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ToolSchema


# Backwards-compatible aliases used by Phase 5 tools
ToolExecutionContext = ToolContext
ToolPermissionLevel = PermissionLevel


class ToolCategory(str, Enum):
    """Tool functional category classifications."""
    DATA = "data"
    CODE = "code"
    WEB = "web"
    SYSTEM = "system"
    GENERAL = "general"
    COMMUNICATION = "communication"


class BaseTool(ABC):
    """Abstract base class for all tools in AEVRIX Agent."""

    name: str = ""
    description: str = ""
    permission_level: PermissionLevel = PermissionLevel.SAFE
    category: str = "general"

    def __init__(
        self,
        name: str = "",
        description: str = "",
        category: Optional[ToolCategory] = None,
        permission_level: Optional[PermissionLevel] = None,
    ):
        if name:
            self.name = name
        if description:
            self.description = description
        if category is not None:
            self.category = category.value if isinstance(category, ToolCategory) else category
        if permission_level is not None:
            self.permission_level = permission_level

    @abstractmethod
    def get_schema(self) -> ToolSchema:
        """Return the machine-readable schema for this tool."""
        raise NotImplementedError("Subclasses must implement get_schema()")

    @abstractmethod
    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        """Execute the tool safely with provided arguments and context.
        
        Args:
            arguments: Validated dictionary of arguments from LLM.
            context: ToolContext containing execution metadata and permissions.
            
        Returns:
            ToolResult containing status, output, or error.
        """
        raise NotImplementedError("Subclasses must implement execute()")

