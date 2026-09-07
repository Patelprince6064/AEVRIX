"""Browser approval flow for sensitive actions."""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

from backend.app.browser.state import BrowserAction, SensitiveActionType, SENSITIVE_ACTIONS
from backend.app.core.logging import logger


class BrowserApprovalRequest:
    def __init__(self, request_id: str, session_id: str, user_id: str,
                 action: BrowserAction, reason: str, risk_level: str):
        self.request_id = request_id
        self.session_id = session_id
        self.user_id = user_id
        self.action = action
        self.reason = reason
        self.risk_level = risk_level
        self.status = "pending"
        self.created_at = datetime.now(tz=timezone.utc)
        self.resolved_at: Optional[datetime] = None
        self.approved: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "session_id": self.session_id,
            "user_id": self.user_id,
            "action": self.action.to_dict(),
            "reason": self.reason,
            "risk_level": self.risk_level,
            "status": self.status,
            "approved": self.approved,
            "created_at": self.created_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class BrowserApprovalManager:
    """Manages approval requests for sensitive browser actions."""

    def __init__(self):
        self._pending: Dict[str, BrowserApprovalRequest] = {}
        self._history: Dict[str, List[Dict[str, Any]]] = {}

    def requires_approval(self, action: BrowserAction) -> tuple[bool, Optional[str]]:
        action_type = action.action_type.lower()
        params = action.parameters

        if action_type == "type":
            text = params.get("text", "")
            if self._contains_sensitive_text(text):
                return True, "Text input contains potentially sensitive data"

        if action_type == "click":
            target = (action.target or params.get("target", "")).lower()
            sensitive_keywords = ["submit", "purchase", "buy", "pay", "delete", "remove",
                                  "confirm", "send", "publish", "post", "accept", "agree"]
            if any(kw in target for kw in sensitive_keywords):
                return True, f"Action '{action_type}' on '{action.target}' may be irreversible"

        if action_type == "navigate":
            url = params.get("url", "")
            if any(kw in url.lower() for kw in ["checkout", "payment", "purchase", "cart"]):
                return True, "Navigating to a payment/checkout page"

        return False, None

    def create_request(self, session_id: str, user_id: str,
                       action: BrowserAction, reason: str) -> BrowserApprovalRequest:
        request = BrowserApprovalRequest(
            request_id=str(uuid.uuid4()),
            session_id=session_id,
            user_id=user_id,
            action=action,
            reason=reason,
            risk_level=action.risk_level,
        )
        self._pending[request.request_id] = request
        history = self._history.setdefault(user_id, [])
        history.append(request.to_dict())
        logger.info(f"Approval required: {reason} (session={session_id})")
        return request

    def approve(self, request_id: str) -> Optional[BrowserApprovalRequest]:
        request = self._pending.get(request_id)
        if not request:
            return None
        request.status = "approved"
        request.approved = True
        request.resolved_at = datetime.now(tz=timezone.utc)
        del self._pending[request_id]
        return request

    def reject(self, request_id: str) -> Optional[BrowserApprovalRequest]:
        request = self._pending.get(request_id)
        if not request:
            return None
        request.status = "rejected"
        request.approved = False
        request.resolved_at = datetime.now(tz=timezone.utc)
        del self._pending[request_id]
        return request

    def get_pending(self, session_id: Optional[str] = None) -> List[Dict]:
        pending = list(self._pending.values())
        if session_id:
            pending = [r for r in pending if r.session_id == session_id]
        return [r.to_dict() for r in pending]

    def get_history(self, user_id: str, limit: int = 50) -> List[Dict]:
        return self._history.get(user_id, [])[-limit:]

    def clear_session(self, session_id: str) -> None:
        to_remove = [rid for rid, r in self._pending.items() if r.session_id == session_id]
        for rid in to_remove:
            del self._pending[rid]

    def _contains_sensitive_text(self, text: str) -> bool:
        import re
        patterns = [
            re.compile(r"password", re.IGNORECASE),
            re.compile(r"api[_-]?key", re.IGNORECASE),
            re.compile(r"secret", re.IGNORECASE),
            re.compile(r"credit[_-]?card", re.IGNORECASE),
            re.compile(r"ssn", re.IGNORECASE),
        ]
        return any(p.search(text) for p in patterns)
