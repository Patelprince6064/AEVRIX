"""Safe Tool Execution Engine with argument validation, permissions, and timeout protection."""
import asyncio
import json
import time
from typing import Any, Dict, Optional

from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel, ToolPermissionError, ToolPermissionManager
from agent.tools.registry import ToolNotFoundError, ToolRegistry
from agent.tools.result import ToolResult
from agent.tools.schema import ToolSchema


class ToolArgumentValidationError(Exception):
    """Raised when provided tool arguments do not match schema."""
    pass


class ToolExecutor:
    """Safely validates, authorizes, and executes tools."""

    def __init__(
        self,
        registry: ToolRegistry,
        permission_manager: Optional[ToolPermissionManager] = None,
        default_timeout_seconds: float = 30.0,
    ):
        self.registry = registry
        self.permission_manager = permission_manager or ToolPermissionManager()
        self.default_timeout_seconds = default_timeout_seconds

    def _validate_arguments(self, schema: ToolSchema, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Validate that all required parameters are provided and clean up types."""
        cleaned_args = dict(arguments)

        # Normalize parameters to a list of (name, param_obj)
        if isinstance(schema.parameters, dict):
            param_list = [(name, prop) for name, prop in schema.parameters.items()]
        else:
            param_list = [(p.name, p) for p in schema.parameters]

        # Check required fields and handle None values
        for p_name, param in param_list:
            p_type = param.type.value if hasattr(param.type, "value") else str(param.type)
            
            # If model passed null / None for an optional parameter, treat as omitted
            if p_name in cleaned_args and cleaned_args[p_name] is None:
                if not param.required:
                    cleaned_args.pop(p_name, None)
                elif getattr(param, "default", None) is not None:
                    cleaned_args[p_name] = param.default

            if param.required and p_name not in cleaned_args:
                raise ToolArgumentValidationError(
                    f"Missing required parameter '{p_name}' for tool '{schema.name}'."
                )

            # Apply defaults if missing
            if p_name not in cleaned_args and getattr(param, "default", None) is not None:
                cleaned_args[p_name] = param.default

            # Basic type validation if value is present
            if p_name in cleaned_args:
                val = cleaned_args[p_name]
                if p_type == "string" and not isinstance(val, str):
                    cleaned_args[p_name] = str(val)
                elif p_type == "integer" and not isinstance(val, int):
                    try:
                        cleaned_args[p_name] = int(val)
                    except (ValueError, TypeError):
                        raise ToolArgumentValidationError(
                            f"Parameter '{p_name}' must be an integer, got: {val}"
                        )
                elif p_type == "number" and not isinstance(val, (int, float)):
                    try:
                        cleaned_args[p_name] = float(val)
                    except (ValueError, TypeError):
                        raise ToolArgumentValidationError(
                            f"Parameter '{p_name}' must be a number, got: {val}"
                        )
                elif p_type == "boolean" and not isinstance(val, bool):
                    if isinstance(val, str):
                        cleaned_args[p_name] = val.lower() in ("true", "1", "yes")

        return cleaned_args

    async def execute(
        self,
        tool_name: str,
        arguments: Dict[str, Any] | str,
        context: Optional[ToolContext] = None,
        timeout: Optional[float] = None,
    ) -> ToolResult:
        """Execute a registered tool safely."""
        start_time = time.perf_counter()
        timeout_val = timeout or self.default_timeout_seconds
        ctx = context or ToolContext()

        # Parse string arguments if JSON
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments) if arguments.strip() else {}
            except json.JSONDecodeError as e:
                duration_ms = (time.perf_counter() - start_time) * 1000
                return ToolResult.fail(
                    tool_name=tool_name,
                    code="MALFORMED_ARGUMENTS",
                    message=f"Failed to parse tool arguments JSON: {str(e)}",
                    duration_ms=duration_ms,
                )

        if not isinstance(arguments, dict):
            arguments = {}

        # 1. Lookup Tool
        try:
            tool = self.registry.get(tool_name)
        except ToolNotFoundError as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            return ToolResult.fail(
                tool_name=tool_name,
                code="TOOL_NOT_FOUND",
                message=f"Tool '{tool_name}' is not registered.",
                duration_ms=duration_ms,
            )

        # 2. Permission Check
        try:
            self.permission_manager.check_permission(
                tool_name=tool.name,
                tool_level=tool.permission_level,
                granted_permissions=ctx.permissions,
            )
        except ToolPermissionError as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            return ToolResult.fail(
                tool_name=tool.name,
                code="PERMISSION_DENIED",
                message=e.message,
                duration_ms=duration_ms,
                details={"required_level": e.required_level},
            )

        # 3. Argument Validation
        try:
            schema = tool.get_schema()
            validated_args = self._validate_arguments(schema, arguments)
        except ToolArgumentValidationError as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            return ToolResult.fail(
                tool_name=tool.name,
                code="INVALID_ARGUMENTS",
                message=str(e),
                duration_ms=duration_ms,
            )

        # 4. Tool Execution with Timeout
        try:
            result = await asyncio.wait_for(
                tool.execute(arguments=validated_args, context=ctx),
                timeout=timeout_val,
            )
            duration_ms = (time.perf_counter() - start_time) * 1000
            result.duration_ms = duration_ms
            return result
        except asyncio.TimeoutError:
            duration_ms = (time.perf_counter() - start_time) * 1000
            return ToolResult.fail(
                tool_name=tool.name,
                code="TOOL_TIMEOUT",
                message=f"Tool execution timed out after {timeout_val} seconds.",
                duration_ms=duration_ms,
            )
        except Exception as e:
            duration_ms = (time.perf_counter() - start_time) * 1000
            return ToolResult.fail(
                tool_name=tool.name,
                code="EXECUTION_ERROR",
                message=f"Tool execution failed: {str(e)}",
                duration_ms=duration_ms,
            )
