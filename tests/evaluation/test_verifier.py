"""Tests for Verifier arithmetic evaluator and claim verification."""
from backend.app.evaluation.models import Evidence, EvidenceType, VerificationState
from backend.app.evaluation.verifier import Verifier


def test_verify_calculation():
    # Correct calculation
    res1 = Verifier.verify_calculation("15 * 4 + 10", "70")
    assert res1.state == VerificationState.VERIFIED
    assert res1.confidence == 1.0

    # Contradicted calculation
    res2 = Verifier.verify_calculation("100 / 4", "50")
    assert res2.state == VerificationState.CONTRADICTED
    assert res2.confidence == 0.0


def test_verify_claim_with_evidence():
    evidence = [
        Evidence(
            evidence_type=EvidenceType.TOOL_RESULT,
            source="tool:database",
            content="Company revenue reached $15.4 million in Q3 2025.",
            confidence=0.95,
        )
    ]

    res = Verifier.verify_claim("Revenue reached 15.4 million during Q3", evidence)
    assert res.state in (VerificationState.VERIFIED, VerificationState.PARTIALLY_VERIFIED)
    assert res.confidence > 0.5


def test_extract_and_verify_claims():
    text = "We computed that 50 * 2 = 100. Total revenue reached fifteen million."
    evidence = [
        Evidence(
            evidence_type=EvidenceType.CALCULATION,
            source="math",
            content="50 * 2 = 100",
            confidence=1.0,
        )
    ]
    results = Verifier.extract_and_verify_claims(text, evidence)
    assert len(results) >= 1
    assert any(r.state == VerificationState.VERIFIED for r in results)
