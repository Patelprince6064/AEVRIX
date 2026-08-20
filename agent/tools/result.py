"""Standardized Tool Result data structure."""
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class ToolError:
    """Structured error payload for tool execution failure."""
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {"code": self.code, "message": self.message}
        if self.details:
            result["details"] = self.details
        return result


@dataclass
class ToolResult:
    """Standardized result returned from tool execution."""
    success: bool
    tool_name: str
    output: Any = None
    error: Optional[ToolError] = None
    duration_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "tool_name": self.tool_name,
            "output": self.output,
            "error": self.error.to_dict() if self.error else None,
            "duration_ms": self.duration_ms,
            "metadata": self.metadata,
        }

    def to_llm_string(self) -> str:
        """Serialize result to string suitable for feeding back to the LLM."""
        if not self.success:
            err_msg = self.error.message if self.error else "Unknown tool error."
            return f"Error executing {self.tool_name}: {err_msg}"

        if isinstance(self.output, (dict, list)):
            import json
            return json.dumps(self.output, indent=2)
        return str(self.output)

    @classmethod
    def ok(cls, tool_name: str, output: Any, duration_ms: float = 0.0, metadata: Optional[Dict[str, Any]] = None) -> "ToolResult":
        return cls(
            success=True,
            tool_name=tool_name,
            output=output,
            duration_ms=duration_ms,
            metadata=metadata or {},
        )

    @classmethod
    def fail(cls, tool_name: str, code: str, message: str, duration_ms: float = 0.0, details: Optional[Dict[str, Any]] = None) -> "ToolResult":
        return cls(
            success=False,
            tool_name=tool_name,
            error=ToolError(code=code, message=message, details=details),
            duration_ms=duration_ms,
        )

    # ------------------------------------------------------------------
    # Aliases for Phase 5 tool compatibility
    # ------------------------------------------------------------------

    @classmethod
    def success_result(cls, tool_name: str, output: Any, duration_ms: float = 0.0, metadata: Optional[Dict[str, Any]] = None) -> "ToolResult":
        """Alias for ok() — returns a successful ToolResult."""
        return cls.ok(tool_name=tool_name, output=output, duration_ms=duration_ms, metadata=metadata)

    @classmethod
    def error_result(cls, tool_name: str, error: str, output: Any = None, code: str = "TOOL_ERROR") -> "ToolResult":
        """Alias for fail() — returns a failed ToolResult with an error message."""
        result = cls.fail(tool_name=tool_name, code=code, message=error)
        if output is not None:
            result.output = output
        return result

