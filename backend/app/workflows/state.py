"""Workflow state management with in-memory store and async locking."""
import json
import asyncio
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

from backend.app.workflows.definition import WorkflowDefinition, WorkflowStatus, ExecutionStatus
from backend.app.core.logging import logger


class WorkflowStateManager:
    """Manages workflow and execution state in memory with async locking."""

    def __init__(self):
        self._workflows: Dict[str, Dict[str, Any]] = {}
        self._executions: Dict[str, Dict[str, Any]] = {}
        self._workflow_versions: Dict[str, List[Dict]] = {}
        self._audit_logs: List[Dict[str, Any]] = []
        self._notifications: List[Dict[str, Any]] = []
        self._lock = asyncio.Lock()
        self._idempotency_keys: set = set()

    async def save_workflow(self, workflow: WorkflowDefinition) -> None:
        async with self._lock:
            data = workflow.to_dict()
            self._workflows[workflow.id] = data

    async def get_workflow(self, workflow_id: str) -> Optional[WorkflowDefinition]:
        async with self._lock:
            data = self._workflows.get(workflow_id)
            if data is None:
                return None
            return WorkflowDefinition.from_dict(data)

    async def delete_workflow(self, workflow_id: str) -> bool:
        async with self._lock:
            if workflow_id in self._workflows:
                del self._workflows[workflow_id]
                return True
            return False

    async def list_workflows(self, user_id: str, status: Optional[str] = None) -> List[WorkflowDefinition]:
        async with self._lock:
            results = []
            for wf in self._workflows.values():
                if wf.get("user_id") == user_id or wf.get("user_id") is None:
                    if status is None or wf.get("status") == status:
                        try:
                            results.append(WorkflowDefinition.from_dict(wf))
                        except Exception:
                            pass
            return results

    async def get_due_workflows(self, current_time: Optional[datetime] = None) -> List[WorkflowDefinition]:
        now = current_time or datetime.now(tz=timezone.utc)
        async with self._lock:
            due = []
            for wf_data in self._workflows.values():
                if wf_data.get("status") != "active":
                    continue
                next_run = wf_data.get("next_run_at")
                if next_run:
                    if isinstance(next_run, str):
                        next_run = datetime.fromisoformat(next_run)
                    if next_run.tzinfo is None:
                        next_run = next_run.replace(tzinfo=timezone.utc)
                    if next_run <= now:
                        try:
                            due.append(WorkflowDefinition.from_dict(wf_data))
                        except Exception:
                            pass
            return due

    async def save_execution(self, execution: Dict[str, Any]) -> None:
        async with self._lock:
            self._executions[execution["id"]] = execution

    async def get_execution(self, execution_id: str) -> Optional[Dict[str, Any]]:
        async with self._lock:
            return self._executions.get(execution_id)

    async def update_execution(self, execution_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        async with self._lock:
            if execution_id in self._executions:
                self._executions[execution_id].update(updates)
                return self._executions[execution_id]
            return None

    async def list_executions(self, workflow_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        async with self._lock:
            execs = [e for e in self._executions.values() if e.get("workflow_id") == workflow_id]
            execs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
            return execs[:limit]

    async def save_version(self, workflow_id: str, version_data: Dict[str, Any]) -> None:
        async with self._lock:
            if workflow_id not in self._workflow_versions:
                self._workflow_versions[workflow_id] = []
            self._workflow_versions[workflow_id].append(version_data)

    async def save_audit_log(self, log_entry: Dict[str, Any]) -> None:
        async with self._lock:
            self._audit_logs.append(log_entry)

    async def get_audit_logs(self, workflow_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        async with self._lock:
            logs = self._audit_logs
            if workflow_id:
                logs = [l for l in logs if l.get("workflow_id") == workflow_id]
            return sorted(logs, key=lambda x: x.get("timestamp", ""), reverse=True)[:limit]

    async def save_notification(self, notification: Dict[str, Any]) -> None:
        async with self._lock:
            self._notifications.append(notification)

    async def get_notifications(self, user_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        async with self._lock:
            notifs = self._notifications
            if user_id:
                notifs = [n for n in notifs if n.get("user_id") == user_id]
            return sorted(notifs, key=lambda x: x.get("timestamp", ""), reverse=True)[:limit]

    def check_idempotency(self, key: str) -> bool:
        if key in self._idempotency_keys:
            return True
        self._idempotency_keys.add(key)
        return False

    def cleanup_idempotency_keys(self, max_age_seconds: int = 3600) -> int:
        return 0
