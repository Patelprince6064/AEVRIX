"""Pydantic schemas for Browser Use task input/output."""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class BrowserUseTaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


TERMINAL_STATUSES = {
    BrowserUseTaskStatus.COMPLETED,
    BrowserUseTaskStatus.FAILED,
    BrowserUseTaskStatus.CANCELLED,
}


class BrowserUseTaskRequest(BaseModel):
    """Validated input for a natural-language browser task."""

    task: str = Field(..., min_length=5, max_length=4000,
                      description="Natural-language browser task, e.g. 'Open example.com and summarize the homepage'.")
    start_url: Optional[str] = Field(default=None, max_length=2048,
                                     description="Optional starting URL for the task.")
    max_steps: int = Field(default=10, ge=1, le=30,
                           description="Maximum agent steps for this task.")
    timeout_seconds: float = Field(default=180.0, ge=10.0, le=900.0,
                                   description="Hard timeout for task execution.")
    require_approval_for_sensitive_actions: bool = Field(
        default=True,
        description="Stop before consequential actions (submit/purchase/publish/delete) instead of executing them.")

    @field_validator("task")
    @classmethod
    def _strip_task(cls, value: str) -> str:
        return value.strip()


class BrowserUseStep(BaseModel):
    """Sanitized metadata for one executed agent step."""

    step: int = 0
    action: str = ""
    url: str = ""
    success: bool = True


class BrowserUseTaskResponse(BaseModel):
    """Stable, serializable result for a browser-use task."""

    task_id: str
    status: BrowserUseTaskStatus
    summary: str = ""
    final_url: str = ""
    extracted_content: List[str] = Field(default_factory=list)
    sources: List[str] = Field(default_factory=list)
    steps: List[BrowserUseStep] = Field(default_factory=list)
    requires_approval: bool = False
    approval_reason: Optional[str] = None
    error: Optional[str] = None
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class BrowserUseApproveRequest(BaseModel):
    """Scoped approval decision for one pending task."""

    decision: str = Field(..., description="'approve' or 'reject'.")
    reason: str = Field(default="", max_length=500)

    @field_validator("decision")
    @classmethod
    def _check_decision(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in ("approve", "reject"):
            raise ValueError("decision must be 'approve' or 'reject'")
        return normalized


class BrowserUseError(BaseModel):
    """Normalized error envelope — never includes stack traces or secrets."""

    code: str
    message: str
    task_id: Optional[str] = None
    retryable: bool = False
