import asyncio
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any

from backend.app.core.config import get_settings
from backend.app.core.logging import logger


class RecoveryManager:
    """Handles workflow recovery from failures, stale executions, and restarts."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()

    async def detect_stale_executions(self, executions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Find executions that are RUNNING but haven't sent a heartbeat recently."""
        stale = []
        timeout = self.settings.WORKFLOW_HEARTBEAT_TIMEOUT
        now = datetime.now(tz=timezone.utc)
        
        for exec_data in executions:
            if exec_data.get("status") != "running":
                continue
            heartbeat = exec_data.get("last_heartbeat")
            if heartbeat is None:
                stale.append({**exec_data, "reason": "no_heartbeat"})
                continue
            if isinstance(heartbeat, str):
                heartbeat = datetime.fromisoformat(heartbeat)
            if heartbeat.tzinfo is None:
                heartbeat = heartbeat.replace(tzinfo=timezone.utc)
            elapsed = (now - heartbeat).total_seconds()
            if elapsed > timeout:
                stale.append({**exec_data, "reason": f"heartbeat_expired_{elapsed:.0f}s"})
        
        return stale

    async def recover_execution(self, execution: Dict[str, Any], checkpoint: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Determine recovery action for a failed/stale execution."""
        max_retries = self.settings.MAX_WORKFLOW_RETRIES
        retry_count = execution.get("retry_count", 0)
        
        if retry_count >= max_retries:
            return {"action": "fail", "reason": f"max_retries_exceeded ({retry_count}/{max_retries})"}
        
        if checkpoint:
            step_index = checkpoint.get("step_index", 0)
            return {"action": "resume_from_checkpoint", "step_index": step_index, "retry_count": retry_count + 1}
        
        return {"action": "restart", "retry_count": retry_count + 1}

    async def classify_failure(self, error: str) -> Dict[str, Any]:
        """Classify error type for recovery strategy."""
        error_lower = error.lower()
        
        if "timeout" in error_lower:
            return {"category": "timeout", "retryable": True, "strategy": "retry_with_longer_timeout"}
        elif "network" in error_lower or "connection" in error_lower:
            return {"category": "network", "retryable": True, "strategy": "retry_with_backoff"}
        elif "permission" in error_lower or "unauthorized" in error_lower:
            return {"category": "permission", "retryable": False, "strategy": "notify_user"}
        elif "rate limit" in error_lower:
            return {"category": "rate_limit", "retryable": True, "strategy": "retry_with_delay"}
        elif "approval" in error_lower:
            return {"category": "approval", "retryable": False, "strategy": "wait_for_approval"}
        else:
            return {"category": "unknown", "retryable": True, "strategy": "retry"}

    async def calculate_retry_delay(self, attempt: int) -> float:
        """Calculate exponential backoff delay for retries."""
        base_delay = 10.0
        max_delay = 300.0
        delay = min(base_delay * (2 ** attempt), max_delay)
        return delay
