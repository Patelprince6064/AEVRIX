"""Tests for ConsistencyChecker."""
from backend.app.evaluation.consistency import ConsistencyChecker
from backend.app.evaluation.models import VerificationResult, VerificationState


def test_consistency_detects_contradicted_verifications():
    verifs = [
        VerificationResult(
            claim="10 * 10 = 50",
            state=VerificationState.CONTRADICTED,
            reason="Calculated 100",
        )
    ]
    issues = ConsistencyChecker.check_consistency("10 * 10 = 50", [], verifs)
    assert len(issues) >= 1
    assert issues[0].issue_type == "contradiction"


def test_consistency_detects_numeric_inconsistencies():
    text = "The overall total is $500. Later we found total is $900 in the same quarter."
    issues = ConsistencyChecker.check_consistency(text, [], [])
    assert any(i.issue_type == "numeric_inconsistency" for i in issues)
