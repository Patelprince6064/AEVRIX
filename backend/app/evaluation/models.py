"""Pure Python data models and enums for Phase 7 Self-Evaluation and Quality Control."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid


class EvaluationStatus(str, Enum):
    """Overall evaluation outcome."""
    PASS = "pass"
    FAIL = "fail"
    NEEDS_REVISION = "needs_revision"
    UNCERTAIN = "uncertain"
    BLOCKED = "blocked"


class EvidenceType(str, Enum):
    """Source domain of captured evidence."""
    TOOL_RESULT = "tool_result"
    FILE = "file"
    DOCUMENT = "document"
    WEB_SOURCE = "web_source"
    CALCULATION = "calculation"
    CODE_OUTPUT = "code_output"
    DATABASE = "database"
    USER_STATEMENT = "user_statement"


class VerificationState(str, Enum):
    """Verification certainty level for a single claim or artifact."""
    VERIFIED = "verified"
    PARTIALLY_VERIFIED = "partially_verified"
    UNSUPPORTED = "unsupported"
    CONTRADICTED = "contradicted"
    UNCERTAIN = "uncertain"


class FailureType(str, Enum):
    """Taxonomy of failures diagnosed by the evaluation system."""
    TOOL_ERROR = "tool_error"
    VALIDATION_ERROR = "validation_error"
    DATA_ERROR = "data_error"
    CODE_ERROR = "code_error"
    NETWORK_ERROR = "network_error"
    PERMISSION_ERROR = "permission_error"
    MISSING_INFORMATION = "missing_information"
    UNSUPPORTED_REQUEST = "unsupported_request"
    TIMEOUT = "timeout"
    RESOURCE_LIMIT = "resource_limit"
    VERIFICATION_FAILURE = "verification_failure"
    CONTRADICTION = "contradiction"


class EvaluationLevel(str, Enum):
    """Rigorousness tier for evaluating a given task."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    ADAPTIVE = "adaptive"


@dataclass
class Requirement:
    """A requirement extracted from the user's request and execution plan."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    description: str = ""
    requirement_type: str = "functional"  # functional, constraint, format, artifact
    required: bool = True
    status: str = "pending"  # satisfied, missing, failed, uncertain


@dataclass
class Evidence:
    """Auditable evidence supporting or contradicting an agent finding."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    evidence_type: EvidenceType = EvidenceType.TOOL_RESULT
    source: str = ""  # tool_name, url, file_path, etc.
    content: str = ""
    location: Optional[str] = None
    confidence: float = 1.0
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Issue:
    """Quality or correctness defect detected during critique."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    issue_type: str = "defect"  # missing_requirement, unsupported_claim, tool_failure, contradiction
    severity: str = "medium"    # low, medium, high, critical
    description: str = ""
    evidence_id: Optional[str] = None
    suggested_fix: Optional[str] = None
    resolved: bool = False


@dataclass
class VerificationResult:
    """Result of verifying a specific claim, calculation, or artifact."""
    claim: str
    state: VerificationState = VerificationState.UNCERTAIN
    evidence_id: Optional[str] = None
    confidence: float = 0.0
    reason: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class QualityScore:
    """Multi-dimensional quality score for an agent response."""
    task_completion: float = 0.0
    correctness: float = 0.0
    evidence_quality: float = 0.0
    requirement_coverage: float = 0.0
    consistency: float = 0.0
    artifact_validity: float = 0.0
    overall_score: float = 0.0

    def to_dict(self) -> Dict[str, float]:
        return {
            "task_completion": round(self.task_completion, 2),
            "correctness": round(self.correctness, 2),
            "evidence_quality": round(self.evidence_quality, 2),
            "requirement_coverage": round(self.requirement_coverage, 2),
            "consistency": round(self.consistency, 2),
            "artifact_validity": round(self.artifact_validity, 2),
            "overall_score": round(self.overall_score, 2),
        }


@dataclass
class ReflectionOutput:
    """Safe, structured reflection output for guiding automated recovery."""
    status: EvaluationStatus = EvaluationStatus.FAIL
    problem_summary: str = ""
    failure_type: FailureType = FailureType.TOOL_ERROR
    recommended_action: str = ""
    severity: str = "medium"
    can_retry: bool = True
    user_visible_summary: str = "Verification identified an issue; running corrective action."


@dataclass
class EvaluationResult:
    """Final comprehensive result emitted by the Evaluation pipeline."""
    evaluation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    status: EvaluationStatus = EvaluationStatus.PASS
    score: QualityScore = field(default_factory=QualityScore)
    evaluation_level: EvaluationLevel = EvaluationLevel.ADAPTIVE
    requirements: List[Requirement] = field(default_factory=list)
    evidence: List[Evidence] = field(default_factory=list)
    issues: List[Issue] = field(default_factory=list)
    verifications: List[VerificationResult] = field(default_factory=list)
    reflection: Optional[ReflectionOutput] = None
    recommended_action: str = "approve"  # approve, retry, clarify, fallback
    user_visible_explanation: str = "All verification checks passed."
