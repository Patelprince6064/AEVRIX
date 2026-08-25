"""Tests for QualityScorer."""
from backend.app.evaluation.models import Evidence, EvidenceType, Issue, Requirement, VerificationResult, VerificationState
from backend.app.evaluation.scoring import QualityScorer


def test_quality_scorer_high_quality():
    reqs = [Requirement(description="Task", required=True, status="satisfied")]
    evidence = [Evidence(evidence_type=EvidenceType.CALCULATION, content="OK", confidence=1.0)]
    verifs = [VerificationResult(claim="OK", state=VerificationState.VERIFIED, confidence=1.0)]

    score = QualityScorer.calculate_scores(
        requirements=reqs,
        evidence=evidence,
        issues=[],
        verifications=verifs,
        candidate_response="Here is the detailed verified solution for your objective.",
    )
    assert score.overall_score >= 0.85
    assert score.task_completion >= 0.8
    assert score.correctness >= 0.9


def test_quality_scorer_critical_issue_caps_score():
    issues = [Issue(issue_type="empty_response", severity="critical", description="Empty")]
    score = QualityScorer.calculate_scores(
        requirements=[],
        evidence=[],
        issues=issues,
        verifications=[],
        candidate_response="",
    )
    assert score.overall_score <= 0.25
