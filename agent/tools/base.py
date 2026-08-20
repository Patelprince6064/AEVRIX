"""Base Tool abstract class."""
from abc import ABC, abstractmethod
from typing import Any, Dict

from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ToolSchema


class BaseTool(ABC):
    """Abstract base class for all tools in NOVA Agent."""

    name: str = ""
    description: str = ""
    permission_level: PermissionLevel = PermissionLevel.SAFE
    category: str = "general"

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
