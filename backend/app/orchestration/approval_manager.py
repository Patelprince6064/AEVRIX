"""Human approval manager for sensitive agent actions."""
import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional
import uuid

logger = logging.getLogger("nova.orchestration.approval")


class ApprovalRequest:
    """A request for human approval of a sensitive action."""
    
    def __init__(
        self,
        task_id: str,
        agent_type: str,
        action: str,
        reason: str = "",
        risk_level: str = "medium",
        expiry_seconds: float = 300.0,
    ):
        self.id = str(uuid.uuid4())
        self.task_id = task_id
        self.agent_type = agent_type
        self.action = action
        self.reason = reason
        self.risk_level = risk_level
        self.status = "pending"
        self.created_at = datetime.now(tz=timezone.utc)
        self.expires_at = self.created_at + timedelta(seconds=expiry_seconds)
        self.resolved_at: Optional[datetime] = None
        self._event = asyncio.Event()
    
    def approve(self) -> None:
        self.status = "approved"
        self.resolved_at = datetime.now(tz=timezone.utc)
        self._event.set()
    
    def reject(self) -> None:
        self.status = "rejected"
        self.resolved_at = datetime.now(tz=timezone.utc)
        self._event.set()
    
    async def wait_for_response(self, timeout: Optional[float] = None) -> str:
        try:
            await asyncio.wait_for(self._event.wait(), timeout=timeout)
        except asyncio.TimeoutError:
            self.status = "expired"
            self.resolved_at = datetime.now(tz=timezone.utc)
        return self.status
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "task_id": self.task_id,
            "agent_type": self.agent_type,
            "action": self.action,
            "reason": self.reason,
            "risk_level": self.risk_level,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class ApprovalManager:
    """Manages human approval requests for sensitive agent actions."""
    
    def __init__(self, expiry_seconds: float = 300.0):
        self.expiry_seconds = expiry_seconds
        self._pending: Dict[str, ApprovalRequest] = {}
        self._history: List[ApprovalRequest] = []
    
    def request_approval(
        self,
        task_id: str,
        agent_type: str,
        action: str,
        reason: str = "",
        risk_level: str = "medium",
    ) -> ApprovalRequest:
        req = ApprovalRequest(
            task_id=task_id,
            agent_type=agent_type,
            action=action,
            reason=reason,
            risk_level=risk_level,
            expiry_seconds=self.expiry_seconds,
        )
        self._pending[req.id] = req
        self._history.append(req)
        logger.info(f"Approval request created: {req.id} for task {task_id}")
        return req
    
    def approve(self, request_id: str) -> bool:
        req = self._pending.get(request_id)
        if req and req.status == "pending":
            req.approve()
            self._pending.pop(request_id, None)
            logger.info(f"Approval granted: {request_id}")
            return True
        return False
    
    def reject(self, request_id: str) -> bool:
        req = self._pending.get(request_id)
        if req and req.status == "pending":
            req.reject()
            self._pending.pop(request_id, None)
            logger.info(f"Approval rejected: {request_id}")
            return True
        return False
    
    def get_pending(self, task_id: Optional[str] = None) -> List[ApprovalRequest]:
        pending = list(self._pending.values())
        if task_id:
            pending = [r for r in pending if r.task_id == task_id]
        return pending
    
    def get_request(self, request_id: str) -> Optional[ApprovalRequest]:
        for req in self._history:
            if req.id == request_id:
                return req
        return None
    
    def check_expired(self) -> List[str]:
        now = datetime.now(tz=timezone.utc)
        expired = []
        for req_id, req in list(self._pending.items()):
            if now > req.expires_at:
                req.status = "expired"
                req.resolved_at = now
                req._event.set()
                expired.append(req_id)
                self._pending.pop(req_id, None)
        return expired
