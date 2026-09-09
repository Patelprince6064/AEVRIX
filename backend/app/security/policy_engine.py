"""Centralized Action Policy Engine for Phase 22.

Every tool execution must pass through this engine before execution.
It enforces risk classification, permissions, sandboxing, and approval requirements.
"""
import logging
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from backend.app.core.config import get_settings

logger = logging.getLogger("nova.security.policy")
settings = get_settings()

SECURITY_POLICY_VERSION = "22.0"


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class PolicyDecision(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"
    SANDBOX_REQUIRED = "sandbox_required"
    RATE_LIMITED = "rate_limited"
    RESOURCE_LIMITED = "resource_limited"


class ToolRiskClassification:
    """Defines risk level and requirements for each tool."""

    CLASSIFICATIONS: Dict[str, Dict[str, Any]] = {
        # LOW RISK - Safe computation and text
        "calculator": {"risk": RiskLevel.LOW, "sandbox": False, "network": False, "approval": False},
        "current_time": {"risk": RiskLevel.LOW, "sandbox": False, "network": False, "approval": False},
        "text_tools": {"risk": RiskLevel.LOW, "sandbox": False, "network": False, "approval": False},
        "file_list": {"risk": RiskLevel.LOW, "sandbox": False, "network": False, "approval": False},
        "file_search": {"risk": RiskLevel.LOW, "sandbox": False, "network": False, "approval": False},
        "file_info": {"risk": RiskLevel.LOW, "sandbox": False, "network": False, "approval": False},
        "document_search": {"risk": RiskLevel.LOW, "sandbox": False, "network": False, "approval": False},

        # MEDIUM RISK - Web and data operations
        "web_search": {"risk": RiskLevel.MEDIUM, "sandbox": False, "network": True, "approval": False},
        "open_url": {"risk": RiskLevel.MEDIUM, "sandbox": False, "network": True, "approval": False},
        "browser_open": {"risk": RiskLevel.MEDIUM, "sandbox": False, "network": True, "approval": False},
        "browser_read": {"risk": RiskLevel.MEDIUM, "sandbox": False, "network": True, "approval": False},
        "browser_scroll": {"risk": RiskLevel.MEDIUM, "sandbox": False, "network": True, "approval": False},
        "file_read": {"risk": RiskLevel.MEDIUM, "sandbox": False, "network": False, "approval": False},
        "memory_create": {"risk": RiskLevel.MEDIUM, "sandbox": False, "network": False, "approval": False},
        "memory_search": {"risk": RiskLevel.MEDIUM, "sandbox": False, "network": False, "approval": False},
        "memory_list": {"risk": RiskLevel.MEDIUM, "sandbox": False, "network": False, "approval": False},

        # HIGH RISK - Code execution, writes, destructive ops
        "python_execute": {"risk": RiskLevel.HIGH, "sandbox": True, "network": False, "approval": False},
        "python_analyze": {"risk": RiskLevel.HIGH, "sandbox": True, "network": False, "approval": False},
        "file_write": {"risk": RiskLevel.HIGH, "sandbox": False, "network": False, "approval": False},
        "file_delete": {"risk": RiskLevel.HIGH, "sandbox": False, "network": False, "approval": True},
        "browser_click": {"risk": RiskLevel.HIGH, "sandbox": False, "network": True, "approval": False},
        "browser_type": {"risk": RiskLevel.HIGH, "sandbox": False, "network": True, "approval": False},
        "browser_navigate": {"risk": RiskLevel.HIGH, "sandbox": False, "network": True, "approval": False},
        "memory_update": {"risk": RiskLevel.HIGH, "sandbox": False, "network": False, "approval": False},
        "memory_delete": {"risk": RiskLevel.HIGH, "sandbox": False, "network": False, "approval": True},
        "generate_document": {"risk": RiskLevel.HIGH, "sandbox": False, "network": False, "approval": False},

        # CRITICAL - Financial, publishing, account changes
        "financial_transaction": {"risk": RiskLevel.CRITICAL, "sandbox": False, "network": True, "approval": True},
        "send_external_message": {"risk": RiskLevel.CRITICAL, "sandbox": False, "network": True, "approval": True},
        "publish_content": {"risk": RiskLevel.CRITICAL, "sandbox": False, "network": True, "approval": True},
        "delete_account_data": {"risk": RiskLevel.CRITICAL, "sandbox": False, "network": False, "approval": True},
        "change_account_settings": {"risk": RiskLevel.CRITICAL, "sandbox": False, "network": True, "approval": True},
    }

    @classmethod
    def get_classification(cls, tool_name: str) -> Dict[str, Any]:
        return cls.CLASSIFICATIONS.get(tool_name, {
            "risk": RiskLevel.HIGH,
            "sandbox": True,
            "network": False,
            "approval": True,
        })

    @classmethod
    def classify_tool(cls, tool_name: str) -> RiskLevel:
        return cls.get_classification(tool_name)["risk"]


class ActionPolicyEngine:
    """Centralized policy engine that authorizes every action before execution."""

    def __init__(self):
        self._rate_limits: Dict[str, List[float]] = {}
        self._blocked_tools: Set[str] = set()
        self._user_quotas: Dict[str, Dict[str, int]] = {}

    def authorize_action(
        self,
        user_id: str,
        tool_name: str,
        arguments: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None,
        user_role: str = "user",
    ) -> PolicyDecision:
        context = context or {}

        if tool_name in self._blocked_tools:
            logger.warning("Blocked tool %s attempted by user %s", tool_name, user_id)
            return PolicyDecision.DENY

        classification = ToolRiskClassification.get_classification(tool_name)
        risk_level = classification["risk"]

        if risk_level == RiskLevel.CRITICAL and user_role not in ("admin", "super_admin"):
            logger.warning("Critical tool %s requires admin role, user %s has %s", tool_name, user_id, user_role)
            return PolicyDecision.REQUIRE_APPROVAL

        if classification["approval"]:
            return PolicyDecision.REQUIRE_APPROVAL

        if self._check_rate_limit(user_id, tool_name):
            return PolicyDecision.RATE_LIMITED

        if self._check_resource_limits(user_id):
            return PolicyDecision.RESOURCE_LIMITED

        if classification["sandbox"]:
            return PolicyDecision.SANDBOX_REQUIRED

        return PolicyDecision.ALLOW

    def _check_rate_limit(self, user_id: str, tool_name: str) -> bool:
        import time
        now = time.time()
        window = 60.0
        max_calls = 30

        key = f"{user_id}:{tool_name}"
        if key not in self._rate_limits:
            self._rate_limits[key] = []

        self._rate_limits[key] = [t for t in self._rate_limits[key] if now - t < window]

        if len(self._rate_limits[key]) >= max_calls:
            logger.warning("Rate limit exceeded for user %s on tool %s", user_id, tool_name)
            return True

        self._rate_limits[key].append(now)
        return False

    def _check_resource_limits(self, user_id: str) -> bool:
        return False

    def block_tool(self, tool_name: str) -> None:
        self._blocked_tools.add(tool_name)
        logger.info("Tool %s blocked by policy engine", tool_name)

    def unblock_tool(self, tool_name: str) -> None:
        self._blocked_tools.discard(tool_name)

    def get_tool_requirements(self, tool_name: str) -> Dict[str, Any]:
        return ToolRiskClassification.get_classification(tool_name)

    def get_policy_version(self) -> str:
        return SECURITY_POLICY_VERSION


_policy_engine: Optional[ActionPolicyEngine] = None


def get_policy_engine() -> ActionPolicyEngine:
    global _policy_engine
    if _policy_engine is None:
        _policy_engine = ActionPolicyEngine()
    return _policy_engine
