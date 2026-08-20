"""Tool Permission classifications and policy checker."""
from enum import Enum
from typing import List, Optional


class PermissionLevel(str, Enum):
    """Tool execution permission classifications."""
    SAFE = "SAFE"                # Pure computation, time, read-only utilities
    RESTRICTED = "RESTRICTED"    # Controlled file reads/writes, web search
    DANGEROUS = "DANGEROUS"      # Code execution, terminal access, database modifications


class ToolPermissionError(Exception):
    """Raised when tool execution is disallowed by permission policy."""
    def __init__(self, message: str, tool_name: str, required_level: str):
        super().__init__(message)
        self.message = message
        self.tool_name = tool_name
        self.required_level = required_level


class ToolPermissionManager:
    """Evaluates whether a tool with a given permission level can be executed."""

    def __init__(self, allowed_levels: Optional[List[PermissionLevel]] = None):
        self.allowed_levels = allowed_levels or [PermissionLevel.SAFE, PermissionLevel.RESTRICTED]

    def check_permission(self, tool_name: str, tool_level: PermissionLevel, granted_permissions: Optional[List[str]] = None) -> bool:
        """Check if tool execution is authorized."""
        # Check global policy
        if tool_level not in self.allowed_levels:
            raise ToolPermissionError(
                f"Tool '{tool_name}' requires permission level '{tool_level.value}', which is globally disabled.",
                tool_name=tool_name,
                required_level=tool_level.value,
            )

        # Check context-granted permissions if specified
        if granted_permissions is not None:
            granted_enums = [
                p if isinstance(p, PermissionLevel) else PermissionLevel(p)
                for p in granted_permissions
                if p in [pl.value for pl in PermissionLevel]
            ]
            if tool_level not in granted_enums:
                raise ToolPermissionError(
                    f"Tool '{tool_name}' execution denied. Context lacks '{tool_level.value}' permission.",
                    tool_name=tool_name,
                    required_level=tool_level.value,
                )

        return True
