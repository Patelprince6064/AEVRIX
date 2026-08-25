"""Pydantic schemas for Phase 7 Evaluation endpoints."""
from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class EvaluationIssueResponse(BaseModel):
    """Schema for an issue identified during evaluation."""
    id: str
    evaluation_id: str
    issue_type: str
    severity: str
    description: str
    evidence_ref: Optional[str] = None
    resolved: bool = False
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VerificationResultResponse(BaseModel):
    """Schema for claim verification output."""
    id: str
    evaluation_id: str
    claim: str
    verification_state: str
    confidence: float
    evidence_id: Optional[str] = None
    reason: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RetryAttemptResponse(BaseModel):
    """Schema for a reflection retry attempt."""
    id: str
    agent_task_id: str
    attempt_number: int
    failure_type: str
    recovery_action: str
    result: str
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EvaluationResponse(BaseModel):
    """Schema for full task evaluation record."""
    id: str
    agent_task_id: str
    status: str
    quality_score: float
    evaluation_type: str
    dimension_scores: Optional[str] = "{}"
    summary: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    issues: List[EvaluationIssueResponse] = Field(default_factory=list)
    verifications: List[VerificationResultResponse] = Field(default_factory=list)

    model_config = ConfigDict(from_attributes=True)


class ManualVerifyRequest(BaseModel):
    """Request payload to trigger manual verification on a task."""
    candidate_response: Optional[str] = None
