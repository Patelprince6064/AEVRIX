"""Security Audit Logger for Phase 22.

Centralized audit logging for all security-relevant events.
"""
import json
import logging
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional

logger = logging.getLogger("nova.security.audit")


class AuditEventType(str, Enum):
    # Authentication
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILED = "login_failed"
    LOGOUT = "logout"
    REGISTER = "register"
    TOKEN_REFRESH = "token_refresh"
    TOKEN_EXPIRED = "token_expired"
    GOOGLE_AUTH = "google_auth"

    # Authorization
    ACCESS_GRANTED = "access_granted"
    ACCESS_DENIED = "access_denied"
    PERMISSION_DENIED = "permission_denied"
    ROLE_ESCALATION_ATTEMPT = "role_escalation_attempt"

    # Tool execution
    TOOL_EXECUTED = "tool_executed"
    TOOL_DENIED = "tool_denied"
    TOOL_SANDBOXED = "tool_sandboxed"
    TOOL_RATE_LIMITED = "tool_rate_limited"
    TOOL_FAILED = "tool_failed"

    # Sandbox
    SANDBOX_VIOLATION = "sandbox_violation"
    SANDBOX_ESCAPE_ATTEMPT = "sandbox_escape_attempt"
    RESOURCE_LIMIT_EXCEEDED = "resource_limit_exceeded"

    # File operations
    FILE_UPLOADED = "file_uploaded"
    FILE_DOWNLOADED = "file_downloaded"
    FILE_DELETED = "file_deleted"
    FILE_ACCESS_DENIED = "file_access_denied"
    FILE_UPLOAD_REJECTED = "file_upload_rejected"
    PATH_TRAVERSAL_ATTEMPT = "path_traversal_attempt"

    # Security events
    PROMPT_INJECTION_DETECTED = "prompt_injection_detected"
    SSRF_ATTEMPT = "ssrf_attempt"
    COMMAND_INJECTION_ATTEMPT = "command_injection_attempt"
    SECRET_LEAK_ATTEMPT = "secret_leak_attempt"

    # Mission
    MISSION_CREATED = "mission_created"
    MISSION_STARTED = "mission_started"
    MISSION_CANCELLED = "mission_cancelled"
    MISSION_SECURITY_VIOLATION = "mission_security_violation"

    # Approval
    APPROVAL_REQUESTED = "approval_requested"
    APPROVAL_GRANTED = "approval_granted"
    APPROVAL_DENIED = "approval_denied"

    # System
    RATE_LIMIT_TRIGGERED = "rate_limit_triggered"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    SECURITY_VIOLATION = "security_violation"


class AuditSeverity(str, Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityAuditLogger:
    """Centralized audit logger for security events."""

    def __init__(self):
        self._events: list = []
        self._max_events = 50000

    def log_event(
        self,
        event_type: AuditEventType,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        action: Optional[str] = None,
        result: str = "success",
        severity: AuditSeverity = AuditSeverity.INFO,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        request_id: Optional[str] = None,
        mission_id: Optional[str] = None,
        task_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> str:
        event_id = str(uuid.uuid4())

        event = {
            "event_id": event_id,
            "event_type": event_type.value,
            "severity": severity.value,
            "user_id": user_id,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "action": action,
            "result": result,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "request_id": request_id,
            "mission_id": mission_id,
            "task_id": task_id,
            "details": details or {},
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        }

        self._events.append(event)

        if len(self._events) > self._max_events:
            self._events = self._events[-self._max_events // 2:]

        log_msg = f"[AUDIT] {event_type.value} user={user_id} resource={resource_type}:{resource_id} result={result}"
        if severity in (AuditSeverity.HIGH, AuditSeverity.CRITICAL):
            logger.warning(log_msg)
        else:
            logger.info(log_msg)

        return event_id

    def log_login(self, user_id: str, success: bool, ip_address: str = "", user_agent: str = "") -> str:
        return self.log_event(
            event_type=AuditEventType.LOGIN_SUCCESS if success else AuditEventType.LOGIN_FAILED,
            user_id=user_id,
            action="login",
            result="success" if success else "failure",
            severity=AuditSeverity.INFO if success else AuditSeverity.MEDIUM,
            ip_address=ip_address,
            user_agent=user_agent,
            details={"success": success},
        )

    def log_tool_execution(
        self, user_id: str, tool_name: str, result: str, decision: str, **kwargs
    ) -> str:
        event_type = AuditEventType.TOOL_EXECUTED
        severity = AuditSeverity.INFO

        if decision == "deny":
            event_type = AuditEventType.TOOL_DENIED
            severity = AuditSeverity.MEDIUM
        elif decision == "sandbox_required":
            event_type = AuditEventType.TOOL_SANDBOXED
            severity = AuditSeverity.LOW
        elif decision == "rate_limited":
            event_type = AuditEventType.TOOL_RATE_LIMITED
            severity = AuditSeverity.MEDIUM

        return self.log_event(
            event_type=event_type,
            user_id=user_id,
            resource_type="tool",
            resource_id=tool_name,
            action="execute",
            result=result,
            severity=severity,
            details={"decision": decision, **kwargs},
        )

    def log_security_violation(
        self, user_id: str, violation_type: str, details: Optional[Dict[str, Any]] = None
    ) -> str:
        return self.log_event(
            event_type=AuditEventType.SECURITY_VIOLATION,
            user_id=user_id,
            resource_type="security",
            action=violation_type,
            result="violation",
            severity=AuditSeverity.HIGH,
            details=details,
        )

    def log_access_denied(
        self, user_id: str, resource_type: str, resource_id: str, reason: str = ""
    ) -> str:
        return self.log_event(
            event_type=AuditEventType.ACCESS_DENIED,
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            action="access",
            result="denied",
            severity=AuditSeverity.MEDIUM,
            details={"reason": reason},
        )

    def log_sandbox_violation(
        self, user_id: str, violation: str, details: Optional[Dict[str, Any]] = None
    ) -> str:
        return self.log_event(
            event_type=AuditEventType.SANDBOX_VIOLATION,
            user_id=user_id,
            resource_type="sandbox",
            action="violation",
            result="blocked",
            severity=AuditSeverity.HIGH,
            details={"violation": violation, **(details or {})},
        )

    def get_events(
        self,
        user_id: Optional[str] = None,
        event_type: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 100,
    ) -> list:
        events = self._events

        if user_id:
            events = [e for e in events if e.get("user_id") == user_id]
        if event_type:
            events = [e for e in events if e.get("event_type") == event_type]
        if severity:
            events = [e for e in events if e.get("severity") == severity]

        return events[-limit:]

    def get_security_summary(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        events = self._events
        if user_id:
            events = [e for e in events if e.get("user_id") == user_id]

        violations = [e for e in events if e.get("severity") in ("high", "critical")]
        denials = [e for e in events if e.get("result") == "denied"]

        return {
            "total_events": len(events),
            "violations": len(violations),
            "denials": len(denials),
            "recent_violations": violations[-10:],
        }


_audit_logger: Optional[SecurityAuditLogger] = None


def get_audit_logger() -> SecurityAuditLogger:
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = SecurityAuditLogger()
    return _audit_logger
