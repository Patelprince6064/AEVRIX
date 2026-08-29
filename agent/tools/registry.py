"""Tool Registry for discovering and storing available tools."""
from typing import Dict, List, Optional

from agent.tools.base import BaseTool
from agent.tools.schema import ToolSchema


class ToolRegistryError(Exception):
    """Exception raised for tool registry operations."""
    pass


class DuplicateToolError(ToolRegistryError):
    """Raised when registering a tool with an already existing name."""
    pass


class ToolNotFoundError(ToolRegistryError):
    """Raised when looking up an unregistered tool."""
    pass


class ToolRegistry:
    """Registry maintaining available tools for AEVRIX Agent."""

    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """Register a tool instance. Raises DuplicateToolError if name already exists."""
        if not tool.name or not tool.name.strip():
            raise ToolRegistryError("Cannot register tool without a valid name.")

        name = tool.name.strip()
        if name in self._tools:
            raise DuplicateToolError(f"Tool with name '{name}' is already registered.")

        self._tools[name] = tool

    def unregister(self, name: str) -> None:
        """Unregister a tool by name."""
        if name not in self._tools:
            raise ToolNotFoundError(f"Cannot unregister: Tool '{name}' not found.")
        del self._tools[name]

    def get(self, name: str) -> BaseTool:
        """Retrieve a tool by name."""
        if name not in self._tools:
            raise ToolNotFoundError(f"Tool '{name}' is not registered.")
        return self._tools[name]

    def exists(self, name: str) -> bool:
        """Check if tool name exists in registry."""
        return name in self._tools

    def has(self, name: str) -> bool:
        """Alias for exists()."""
        return self.exists(name)

    def list(self) -> List[BaseTool]:
        """List all registered tools."""
        return list(self._tools.values())

    def get_schemas(self) -> List[ToolSchema]:
        """Return a list of ToolSchema objects for all registered tools."""
        return [tool.get_schema() for tool in self._tools.values()]

    def get_openai_tools(self) -> List[dict]:
        """Return list of tools in OpenAI function calling JSON schema format."""
        return [tool.get_schema().to_openai_tool() for tool in self._tools.values()]
