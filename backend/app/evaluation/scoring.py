"""Quality scoring across 6 evaluation dimensions."""
from typing import List, Optional

from backend.app.evaluation.models import (
    Evidence,
    Issue,
    QualityScore,
    Requirement,
    VerificationResult,
    VerificationState,
)


class QualityScorer:
    """Calculates multi-dimensional quality scores and composite rating."""

    @staticmethod
    def calculate_scores(
        requirements: List[Requirement],
        evidence: List[Evidence],
        issues: List[Issue],
        verifications: List[VerificationResult],
        candidate_response: str,
    ) -> QualityScore:
        """Compute normalized scores (0.0 - 1.0) across all 6 dimensions."""
        # 1. Requirement Coverage
        if requirements:
            satisfied = sum(1 for r in requirements if r.status == "satisfied")
            req_coverage = satisfied / len(requirements)
        else:
            req_coverage = 1.0 if candidate_response and len(candidate_response.strip()) > 10 else 0.5

        # 2. Evidence Quality
        if evidence:
            avg_conf = sum(e.confidence for e in evidence) / len(evidence)
            evidence_quality = min(1.0, max(0.0, avg_conf))
        else:
            # For short conversational tasks with no tools, baseline evidence is reasonable
            evidence_quality = 0.8 if len(candidate_response.split()) < 30 else 0.6

        # 3. Correctness
        if verifications:
            verified_count = sum(1 for v in verifications if v.state == VerificationState.VERIFIED)
            partial_count = sum(1 for v in verifications if v.state == VerificationState.PARTIALLY_VERIFIED)
            contradicted_count = sum(1 for v in verifications if v.state == VerificationState.CONTRADICTED)

            correctness = (verified_count + 0.5 * partial_count) / max(len(verifications), 1)
            if contradicted_count > 0:
                correctness = max(0.0, correctness - 0.3 * contradicted_count)
        else:
            correctness = 0.85

        # 4. Consistency
        contradiction_issues = [i for i in issues if i.issue_type in ("contradiction", "numeric_inconsistency")]
        if contradiction_issues:
            consistency = max(0.0, 1.0 - 0.4 * len(contradiction_issues))
        else:
            consistency = 1.0

        # 5. Artifact Validity
        file_evidence = [e for e in evidence if e.evidence_type.value == "file"]
        if file_evidence:
            valid_files = sum(1 for f in file_evidence if f.confidence >= 0.8)
            artifact_validity = valid_files / len(file_evidence)
        else:
            artifact_validity = 1.0  # N/A

        # 6. Task Completion
        critical_issues = [i for i in issues if i.severity == "critical"]
        high_issues = [i for i in issues if i.severity == "high"]

        if critical_issues:
            task_completion = 0.1
        elif high_issues:
            task_completion = max(0.2, 0.7 - 0.2 * len(high_issues))
        else:
            task_completion = min(1.0, 0.5 * req_coverage + 0.5 * correctness)

        # Weighted Overall Score
        overall = (
            0.25 * task_completion +
            0.25 * correctness +
            0.15 * evidence_quality +
            0.15 * req_coverage +
            0.10 * consistency +
            0.10 * artifact_validity
        )

        # Apply hard caps if critical issues or contradictions exist
        if critical_issues:
            overall = min(overall, 0.25)
        elif contradiction_issues:
            overall = min(overall, 0.50)

        return QualityScore(
            task_completion=round(task_completion, 2),
            correctness=round(correctness, 2),
            evidence_quality=round(evidence_quality, 2),
            requirement_coverage=round(req_coverage, 2),
            consistency=round(consistency, 2),
            artifact_validity=round(artifact_validity, 2),
            overall_score=round(min(1.0, max(0.0, overall)), 2),
        )
