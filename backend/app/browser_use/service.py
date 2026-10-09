"""Task lifecycle service for Browser Use tasks.

Lifecycle: queued -> running -> (awaiting_approval) -> completed | failed | cancelled

- One isolated browser-use Agent run per task; a semaphore bounds concurrency.
- Task records are persisted to BrowserUseTaskDB and scoped to the owner.
- Cancellation is cooperative: the running Agent coroutine is cancelled and
  browser resources are released by the adapter's finally block.
- Approval semantics (Phase 1): when the agent reaches a consequential action
  it is instructed to STOP, not execute. Approving records the user's scoped,
  single-use decision and marks the task completed; rejecting cancels it. The
  consequential action itself is never executed automatically.
"""
import asyncio
import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.app.browser_use.adapter import (
    BrowserUseConfigError,
    run_browser_use_task,
)
from backend.app.browser_use.schemas import (
    BrowserUseTaskRequest,
    BrowserUseTaskResponse,
    BrowserUseTaskStatus,
    BrowserUseStep,
    TERMINAL_STATUSES,
)
from backend.app.browser_use.security import task_requests_blocked_transaction
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class _TaskRecord:
    task_id: str
    user_id: str
    task: str
    start_url: Optional[str]
    max_steps: int
    timeout_seconds: float
    require_approval: bool
    status: BrowserUseTaskStatus = BrowserUseTaskStatus.QUEUED
    summary: str = ""
    final_url: str = ""
    extracted_content: List[str] = field(default_factory=list)
    sources: List[str] = field(default_factory=list)
    steps: List[Dict[str, Any]] = field(default_factory=list)
    requires_approval: bool = False
    approval_reason: Optional[str] = None
    approval: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    error_code: Optional[str] = None
    created_at: datetime = field(default_factory=_utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    handle: Optional[asyncio.Task] = None


class BrowserUseBusy(RuntimeError):
    """Raised when the concurrency limit is reached (maps to HTTP 429)."""


class BrowserUseRejected(ValueError):
    """Raised when the task goal is rejected fail-fast (maps to HTTP 400)."""


class BrowserUseTaskService:
    """Singleton orchestrating browser-use task execution."""

    _instance: Optional["BrowserUseTaskService"] = None

    def __init__(self) -> None:
        self._tasks: Dict[str, _TaskRecord] = {}
        self._lock = asyncio.Lock()
        self._semaphore: Optional[asyncio.Semaphore] = None

    @classmethod
    def get_instance(cls) -> "BrowserUseTaskService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _get_semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            limit = max(1, int(get_settings().BROWSER_USE_MAX_CONCURRENT_TASKS))
            self._semaphore = asyncio.Semaphore(limit)
        return self._semaphore

    # ─── Submission ──────────────────────────────────────────────────────

    async def submit(self, user_id: str, request: BrowserUseTaskRequest) -> BrowserUseTaskResponse:
        settings = get_settings()
        if not settings.BROWSER_USE_ENABLED:
            raise BrowserUseConfigError(
                "Browser automation is disabled (BROWSER_USE_ENABLED=false).")
        blocked = task_requests_blocked_transaction(request.task)
        if blocked:
            raise BrowserUseRejected(blocked)
        max_steps = min(request.max_steps, int(settings.BROWSER_USE_MAX_STEPS))
        timeout = min(request.timeout_seconds, float(settings.BROWSER_USE_TIMEOUT_SECONDS))

        async with self._lock:
            active = sum(1 for r in self._tasks.values()
                         if r.status in (BrowserUseTaskStatus.QUEUED, BrowserUseTaskStatus.RUNNING))
            if active >= max(1, int(settings.BROWSER_USE_MAX_CONCURRENT_TASKS)):
                raise BrowserUseBusy(
                    f"Too many concurrent browser tasks ({active}). Try again later.")
            record = _TaskRecord(
                task_id=str(uuid.uuid4()), user_id=user_id,
                task=request.task, start_url=request.start_url,
                max_steps=max_steps, timeout_seconds=timeout,
                require_approval=request.require_approval_for_sensitive_actions,
            )
            self._tasks[record.task_id] = record
            record.handle = asyncio.create_task(self._run(record))
        logger.info("browser-use task created: %s (user=%s)", record.task_id, user_id)
        await self._persist(record)
        return self._to_response(record)

    # ─── Execution ───────────────────────────────────────────────────────

    async def _run(self, record: _TaskRecord) -> None:
        sem = self._get_semaphore()
        async with sem:
            # A cancel may have arrived while queued.
            if record.status == BrowserUseTaskStatus.CANCELLED:
                await self._persist(record)
                return
            record.status = BrowserUseTaskStatus.RUNNING
            record.started_at = _utcnow()
            await self._persist(record)
            logger.info("browser-use task started: %s", record.task_id)
            try:
                result = await run_browser_use_task(
                    task=record.task, task_id=record.task_id,
                    start_url=record.start_url, max_steps=record.max_steps,
                    timeout_seconds=record.timeout_seconds)
            except asyncio.CancelledError:
                record.status = BrowserUseTaskStatus.CANCELLED
                record.completed_at = _utcnow()
                record.error = "Task cancelled by user."
                record.error_code = "CANCELLED"
                logger.info("browser-use task cancelled: %s", record.task_id)
                await self._persist(record)
                raise
            except BrowserUseConfigError as exc:
                record.status = BrowserUseTaskStatus.FAILED
                record.completed_at = _utcnow()
                record.error, record.error_code = str(exc), "CONFIG_ERROR"
                logger.warning("browser-use task %s config error: %s", record.task_id, exc)
                await self._persist(record)
                return
            except Exception as exc:
                record.status = BrowserUseTaskStatus.FAILED
                record.completed_at = _utcnow()
                record.error, record.error_code = "Unexpected execution error.", "UNEXPECTED_ERROR"
                logger.exception("browser-use task %s unexpected error: %s", record.task_id, exc)
                await self._persist(record)
                return

            record.summary = result.summary
            record.final_url = result.final_url
            record.extracted_content = result.extracted_content
            record.sources = result.sources
            record.steps = [s.model_dump() if hasattr(s, "model_dump") else dict(s)
                            for s in result.steps]
            if result.status == "completed" and result.requires_approval and record.require_approval:
                record.status = BrowserUseTaskStatus.AWAITING_APPROVAL
                record.requires_approval = True
                record.approval_reason = result.approval_reason
                logger.info("browser-use task awaiting approval: %s", record.task_id)
            elif result.status == "completed":
                record.status = BrowserUseTaskStatus.COMPLETED
                record.completed_at = _utcnow()
                logger.info("browser-use task completed: %s", record.task_id)
            else:
                record.status = BrowserUseTaskStatus.FAILED
                record.completed_at = _utcnow()
                record.error = result.error.message if result.error else "Task failed."
                record.error_code = result.error.code if result.error else "TASK_FAILED"
                logger.info("browser-use task failed: %s (%s)", record.task_id, record.error_code)
            await self._persist(record)

    # ─── Reads / mutations ───────────────────────────────────────────────

    def get(self, task_id: str, user_id: str) -> Optional[BrowserUseTaskResponse]:
        record = self._tasks.get(task_id)
        if record is None or record.user_id != user_id:
            return None
        return self._to_response(record)

    def list(self, user_id: str, limit: int = 20, offset: int = 0) -> List[BrowserUseTaskResponse]:
        owned = [r for r in self._tasks.values() if r.user_id == user_id]
        owned.sort(key=lambda r: r.created_at, reverse=True)
        return [self._to_response(r) for r in owned[offset:offset + limit]]

    async def cancel(self, task_id: str, user_id: str) -> Optional[BrowserUseTaskResponse]:
        async with self._lock:
            record = self._tasks.get(task_id)
            if record is None or record.user_id != user_id:
                return None
            if record.status in TERMINAL_STATUSES:
                return self._to_response(record)
            record.status = BrowserUseTaskStatus.CANCELLED
            record.completed_at = _utcnow()
            record.error, record.error_code = "Task cancelled by user.", "CANCELLED"
            handle = record.handle
        if handle and not handle.done():
            handle.cancel()
        else:
            await self._persist(record)
        logger.info("browser-use task cancel requested: %s", task_id)
        return self._to_response(record)

    async def decide_approval(self, task_id: str, user_id: str,
                              decision: str, reason: str = "") -> Optional[BrowserUseTaskResponse]:
        """Resolve a pending approval. Single-use: only AWAITING_APPROVAL tasks."""
        async with self._lock:
            record = self._tasks.get(task_id)
            if record is None or record.user_id != user_id:
                return None
            if record.status != BrowserUseTaskStatus.AWAITING_APPROVAL:
                return self._to_response(record)
            record.approval = {
                "decision": decision,
                "reason": (reason or "")[:500],
                "decided_by": user_id,
                "decided_at": _utcnow().isoformat(),
                "scope": {"task_id": task_id, "action": record.approval_reason or ""},
            }
            record.requires_approval = False
            if decision == "approve":
                # Acknowledgement only: the consequential action is NOT executed.
                record.status = BrowserUseTaskStatus.COMPLETED
                record.completed_at = _utcnow()
                logger.info("browser-use task %s approval granted by %s", task_id, user_id)
            else:
                record.status = BrowserUseTaskStatus.CANCELLED
                record.completed_at = _utcnow()
                record.error, record.error_code = "Rejected at approval checkpoint.", "REJECTED"
                logger.info("browser-use task %s approval rejected by %s", task_id, user_id)
        await self._persist(record)
        return self._to_response(record)

    # ─── Mapping / persistence ───────────────────────────────────────────

    def _to_response(self, record: _TaskRecord) -> BrowserUseTaskResponse:
        steps = []
        for raw in record.steps:
            try:
                steps.append(BrowserUseStep(**raw) if isinstance(raw, dict)
                             else BrowserUseStep(step=0, action=str(raw)))
            except Exception:
                continue
        return BrowserUseTaskResponse(
            task_id=record.task_id, status=record.status, summary=record.summary,
            final_url=record.final_url, extracted_content=record.extracted_content,
            sources=record.sources, steps=steps,
            requires_approval=record.requires_approval,
            approval_reason=record.approval_reason, error=record.error,
            created_at=record.created_at, started_at=record.started_at,
            completed_at=record.completed_at)

    async def _persist(self, record: _TaskRecord) -> None:
        """Best-effort persistence; in-memory state is authoritative for the demo DB."""
        try:
            if (get_settings().APP_ENV or "").lower() == "testing":
                return  # never touch the dev database from tests
            from backend.app.db.database import AsyncSessionLocal
            from backend.app.db.models import BrowserUseTaskDB
            async with AsyncSessionLocal() as session:
                row = await session.get(BrowserUseTaskDB, record.task_id)
                payload = dict(
                    user_id=record.user_id, task=record.task[:4000],
                    start_url=(record.start_url or "")[:2048],
                    max_steps=record.max_steps, status=record.status.value,
                    summary=record.summary[:8000], final_url=record.final_url[:2048],
                    result_json=json.dumps({
                        "extracted_content": record.extracted_content,
                        "sources": record.sources, "steps": record.steps,
                    })[:60000],
                    error=(record.error or "")[:2000],
                    error_code=record.error_code or "",
                    requires_approval=record.requires_approval,
                    approval_reason=(record.approval_reason or "")[:2000],
                    approval_json=json.dumps(record.approval or {})[:4000],
                    started_at=record.started_at, completed_at=record.completed_at,
                )
                if row is None:
                    row = BrowserUseTaskDB(id=record.task_id, created_at=record.created_at, **payload)
                    session.add(row)
                else:
                    for key, value in payload.items():
                        setattr(row, key, value)
                await session.commit()
        except Exception as exc:
            logger.warning("browser-use persist warning for %s: %s", record.task_id, exc)


def get_browser_use_service() -> BrowserUseTaskService:
    return BrowserUseTaskService.get_instance()
