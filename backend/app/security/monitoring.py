"""Security Monitoring for Phase 22.

Detects suspicious patterns and anomalous behavior.
"""
import logging
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from backend.app.core.config import get_settings
from backend.app.security.audit import AuditEventType, AuditSeverity, get_audit_logger

logger = logging.getLogger("nova.security.monitoring")
settings = get_settings()


class ThreatLevel(str):
    NORMAL = "normal"
    ELEVATED = "elevated"
    HIGH = "high"
    CRITICAL = "critical"


class SecurityMonitor:
    """Monitors for suspicious activity patterns."""

    def __init__(self):
        self._events: Dict[str, List[float]] = defaultdict(list)
        self._user_events: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))
        self._blocked_ips: Dict[str, float] = {}
        self._blocked_users: Dict[str, float] = {}
        self._alert_callbacks: list = []

    def record_event(self, event_type: str, user_id: str = "", ip_address: str = "") -> None:
        now = time.time()
        self._events[event_type].append(now)
        self._events[event_type] = [t for t in self._events[event_type] if now - t < 3600]

        if user_id:
            self._user_events[user_id][event_type].append(now)
            self._user_events[user_id][event_type] = [
                t for t in self._user_events[user_id][event_type] if now - t < 3600
            ]

    def check_brute_force(self, user_id: str, window_seconds: int = 300, max_attempts: int = 10) -> bool:
        now = time.time()
        events = self._user_events.get(user_id, {}).get("login_failed", [])
        recent = [t for t in events if now - t < window_seconds]
        return len(recent) >= max_attempts

    def check_rate_abuse(self, user_id: str, event_type: str, window_seconds: int = 60, max_count: int = 100) -> bool:
        now = time.time()
        events = self._user_events.get(user_id, {}).get(event_type, [])
        recent = [t for t in events if now - t < window_seconds]
        return len(recent) >= max_count

    def check_sandbox_violations(self, user_id: str, window_seconds: int = 3600, max_count: int = 5) -> bool:
        now = time.time()
        events = self._user_events.get(user_id, {}).get("sandbox_violation", [])
        recent = [t for t in events if now - t < window_seconds]
        return len(recent) >= max_count

    def check_tool_abuse(self, user_id: str, window_seconds: int = 60, max_count: int = 50) -> bool:
        return self.check_rate_abuse(user_id, "tool_executed", window_seconds, max_count)

    def check_injection_attempts(self, user_id: str, window_seconds: int = 3600, max_count: int = 3) -> bool:
        now = time.time()
        events = self._user_events.get(user_id, {}).get("prompt_injection", [])
        recent = [t for t in events if now - t < window_seconds]
        return len(recent) >= max_count

    def check_file_abuse(self, user_id: str, window_seconds: int = 3600, max_count: int = 20) -> bool:
        return self.check_rate_abuse(user_id, "file_upload", window_seconds, max_count)

    def assess_threat_level(self, user_id: str) -> str:
        if self.check_brute_force(user_id, 300, 10):
            return ThreatLevel.CRITICAL

        if self.check_sandbox_violations(user_id):
            return ThreatLevel.HIGH

        if self.check_injection_attempts(user_id):
            return ThreatLevel.HIGH

        if self.check_tool_abuse(user_id):
            return ThreatLevel.ELEVATED

        return ThreatLevel.NORMAL

    def should_block_user(self, user_id: str) -> bool:
        if user_id in self._blocked_users:
            if time.time() < self._blocked_users[user_id]:
                return True
            else:
                del self._blocked_users[user_id]
        return False

    def block_user(self, user_id: str, duration_seconds: float = 3600) -> None:
        self._blocked_users[user_id] = time.time() + duration_seconds
        logger.warning("User %s blocked for %.0f seconds", user_id, duration_seconds)

    def should_block_ip(self, ip_address: str) -> bool:
        if ip_address in self._blocked_ips:
            if time.time() < self._blocked_ips[ip_address]:
                return True
            else:
                del self._blocked_ips[ip_address]
        return False

    def block_ip(self, ip_address: str, duration_seconds: float = 3600) -> None:
        self._blocked_ips[ip_address] = time.time() + duration_seconds
        logger.warning("IP %s blocked for %.0f seconds", ip_address, duration_seconds)

    def get_user_activity(self, user_id: str) -> Dict[str, Any]:
        events = self._user_events.get(user_id, {})
        now = time.time()
        return {
            user_id: {
                event_type: len([t for t in timestamps if now - t < 3600])
                for event_type, timestamps in events.items()
            }
        }

    def get_threat_summary(self) -> Dict[str, Any]:
        now = time.time()
        return {
            "active_ip_blocks": sum(1 for t in self._blocked_ips.values() if t > now),
            "active_user_blocks": sum(1 for t in self._blocked_users.values() if t > now),
            "total_events_last_hour": sum(
                len([t for t in timestamps if now - t < 3600])
                for timestamps in self._events.values()
            ),
        }


_monitor: Optional[SecurityMonitor] = None


def get_security_monitor() -> SecurityMonitor:
    global _monitor
    if _monitor is None:
        _monitor = SecurityMonitor()
    return _monitor
