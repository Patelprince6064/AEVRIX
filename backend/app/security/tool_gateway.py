"""Tool Security Gateway for Phase 22.

All tool invocations must pass through this gateway.
It applies the policy engine, validates inputs, and enforces sandboxing.
"""
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from backend.app.core.config import get_settings
from backend.app.security.policy_engine import (
    ActionPolicyEngine,
    PolicyDecision,
    RiskLevel,
    get_policy_engine,
)
from backend.app.security.secret_redaction import get_secret_redactor

logger = logging.getLogger("nova.security.gateway")
settings = get_settings()


class ToolExecutionRecord:
    """Record of a tool execution for audit purposes."""

    def __init__(
        self,
        tool_name: str,
        user_id: str,
        decision: PolicyDecision,
        arguments: Dict[str, Any],
        result: Optional[Dict[str, Any]] = None,
        duration_ms: float = 0,
        error: Optional[str] = None,
        mission_id: Optional[str] = None,
        task_id: Optional[str] = None,
    ):
        self.tool_name = tool_name
        self.user_id = user_id
        self.decision = decision
        self.arguments = arguments
        self.result = result
        self.duration_ms = duration_ms
        self.error = error
        self.mission_id = mission_id
        self.task_id = task_id
        self.timestamp = datetime.now(tz=timezone.utc)
        self.request_id = f"tool-{int(time.time()*1000)}"


class ToolSecurityGateway:
    """Gateway that enforces security policy for every tool invocation."""

    def __init__(self, policy_engine: Optional[ActionPolicyEngine] = None):
        self._policy = policy_engine or get_policy_engine()
        self._redactor = get_secret_redactor()
        self._execution_history: List[ToolExecutionRecord] = []
        self._blocked_arguments: Dict[str, List[str]] = {
            "python_execute": ["__import__", "eval", "exec", "compile", "open('/etc"],
            "file_delete": ["../", "..\\", "/etc", "/usr", "/var", "C:\\Windows"],
            "file_write": ["../", "..\\", "/etc", "/usr", "/var", "C:\\Windows"],
            "browser_navigate": ["javascript:", "data:", "file://"],
            "open_url": ["javascript:", "data:", "file://"],
        }

    def validate_tool_call(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        user_id: str,
        user_role: str = "user",
        context: Optional[Dict[str, Any]] = None,
    ) -> PolicyDecision:
        decision = self._policy.authorize_action(
            user_id=user_id,
            tool_name=tool_name,
            arguments=arguments,
            context=context,
            user_role=user_role,
        )

        if decision == PolicyDecision.ALLOW or decision == PolicyDecision.SANDBOX_REQUIRED:
            if not self._validate_arguments(tool_name, arguments):
                logger.warning(
                    "Blocked %s for user %s: argument validation failed",
                    tool_name, user_id,
                )
                return PolicyDecision.DENY

        return decision

    def _validate_arguments(self, tool_name: str, arguments: Dict[str, Any]) -> bool:
        blocked = self._blocked_arguments.get(tool_name, [])
        args_str = str(arguments).lower()

        for pattern in blocked:
            if pattern.lower() in args_str:
                logger.warning(
                    "Blocked dangerous argument pattern '%s' in tool %s",
                    pattern, tool_name,
                )
                return False

        return True

    def execute_tool(
        self,
        tool_name: str,
        tool_fn: Callable,
        arguments: Dict[str, Any],
        user_id: str,
        user_role: str = "user",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        start = time.time()
        context = context or {}

        decision = self.validate_tool_call(
            tool_name=tool_name,
            arguments=arguments,
            user_id=user_id,
            user_role=user_role,
            context=context,
        )

        if decision == PolicyDecision.DENY:
            return {
                "success": False,
                "error": f"Tool '{tool_name}' denied by security policy",
                "decision": decision.value,
            }

        if decision == PolicyDecision.REQUIRE_APPROVAL:
            return {
                "success": False,
                "error": f"Tool '{tool_name}' requires approval",
                "decision": decision.value,
                "requires_approval": True,
                "risk_level": ToolRiskClassification_classify(tool_name),
            }

        if decision == PolicyDecision.RATE_LIMITED:
            return {
                "success": False,
                "error": "Rate limit exceeded for this tool",
                "decision": decision.value,
            }

        if decision == PolicyDecision.RESOURCE_LIMITED:
            return {
                "success": False,
                "error": "Resource limit exceeded",
                "decision": decision.value,
            }

        try:
            result = tool_fn(**arguments)
            duration_ms = (time.time() - start) * 1000

            record = ToolExecutionRecord(
                tool_name=tool_name,
                user_id=user_id,
                decision=decision,
                arguments=self._redactor.redact_dict(arguments),
                result={"success": True} if isinstance(result, dict) else {"output_length": len(str(result))},
                duration_ms=duration_ms,
                mission_id=context.get("mission_id"),
                task_id=context.get("task_id"),
            )
            self._execution_history.append(record)

            if len(self._execution_history) > 10000:
                self._execution_history = self._execution_history[-5000:]

            return result

        except Exception as e:
            duration_ms = (time.time() - start) * 1000
            error_msg = str(e)

            record = ToolExecutionRecord(
                tool_name=tool_name,
                user_id=user_id,
                decision=decision,
                arguments=self._redactor.redact_dict(arguments),
                duration_ms=duration_ms,
                error=error_msg[:500],
                mission_id=context.get("mission_id"),
                task_id=context.get("task_id"),
            )
            self._execution_history.append(record)

            return {
                "success": False,
                "error": f"Tool execution failed: {error_msg[:200]}",
                "decision": decision.value,
            }

    def get_execution_history(
        self, user_id: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        records = self._execution_history
        if user_id:
            records = [r for r in records if r.user_id == user_id]
        return [
            {
                "tool_name": r.tool_name,
                "user_id": r.user_id,
                "decision": r.decision.value,
                "duration_ms": r.duration_ms,
                "error": r.error,
                "timestamp": r.timestamp.isoformat(),
                "request_id": r.request_id,
            }
            for r in records[-limit:]
        ]


def ToolRiskClassification_classify(tool_name: str) -> str:
    from backend.app.security.policy_engine import ToolRiskClassification
    return ToolRiskClassification.classify_tool(tool_name).value


_gateway: Optional[ToolSecurityGateway] = None


def get_tool_gateway() -> ToolSecurityGateway:
    global _gateway
    if _gateway is None:
        _gateway = ToolSecurityGateway()
    return _gateway
