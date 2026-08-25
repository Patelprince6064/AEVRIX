"""Tests for Phase 7 pure data models and enums."""
from backend.app.evaluation.models import (
    EvaluationLevel,
    EvaluationResult,
    EvaluationStatus,
    Evidence,
    EvidenceType,
    FailureType,
    Issue,
    QualityScore,
    ReflectionOutput,
    Requirement,
    VerificationResult,
    VerificationState,
)


def test_models_instantiation():
    req = Requirement(description="Compute total sales", requirement_type="calculation", required=True)
    assert req.description == "Compute total sales"
    assert req.status == "pending"

    ev = Evidence(
        evidence_type=EvidenceType.TOOL_RESULT,
        source="tool:calculator",
        content="25 + 75 = 100",
        confidence=0.95,
    )
    assert ev.evidence_type == EvidenceType.TOOL_RESULT
    assert ev.confidence == 0.95

    issue = Issue(
        issue_type="missing_requirement",
        severity="high",
        description="Missing summary table",
        suggested_fix="Add table",
    )
    assert issue.severity == "high"

    verif = VerificationResult(
        claim="25 + 75 = 100",
        state=VerificationState.VERIFIED,
        confidence=1.0,
        reason="Calculation matches",
    )
    assert verif.state == VerificationState.VERIFIED

    score = QualityScore(
        task_completion=1.0,
        correctness=0.9,
        evidence_quality=0.8,
        requirement_coverage=1.0,
        consistency=1.0,
        artifact_validity=1.0,
        overall_score=0.95,
    )
    assert score.to_dict()["overall_score"] == 0.95
    assert score.to_dict()["task_completion"] == 1.0

    reflection = ReflectionOutput(
        status=EvaluationStatus.PASS,
        problem_summary="None",
        failure_type=FailureType.TOOL_ERROR,
        recommended_action="Approve",
        user_visible_summary="Verified",
    )
    assert reflection.status == EvaluationStatus.PASS
