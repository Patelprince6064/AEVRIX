"""Consistency and contradiction checking across response text, evidence, and artifacts."""
import re
from typing import List

from backend.app.evaluation.models import Evidence, Issue, VerificationResult, VerificationState


class ConsistencyChecker:
    """Detects self-contradictions and mismatches between agent responses and recorded facts."""

    @staticmethod
    def check_consistency(
        candidate_response: str,
        evidence: List[Evidence],
        verifications: List[VerificationResult],
    ) -> List[Issue]:
        """Inspect for contradictions between response claims and verified evidence."""
        issues: List[Issue] = []
        response_lower = (candidate_response or "").lower()

        # 1. Contradicted verification results
        for verif in verifications:
            if verif.state == VerificationState.CONTRADICTED:
                issues.append(
                    Issue(
                        issue_type="contradiction",
                        severity="high",
                        description=f"Direct contradiction detected: {verif.claim}. Reason: {verif.reason}",
                        evidence_id=verif.evidence_id,
                        suggested_fix="Correct the stated claim to match the verified factual calculation/evidence.",
                    )
                )

        # 2. Check if text claims "no results" while evidence found results
        has_positive_evidence = any(
            e.evidence_type.value in ("web_source", "tool_result") and len(e.content) > 50
            for e in evidence
        )
        if has_positive_evidence and any(p in response_lower for p in ["could not find any information", "no results found", "no data exists"]):
            issues.append(
                Issue(
                    issue_type="evidence_omission",
                    severity="medium",
                    description="Response claims no data was found, but tool execution captured relevant evidence.",
                    suggested_fix="Synthesize the findings captured in the tool output instead of claiming failure.",
                )
            )

        # 3. Check for obvious internal numeric contradictions in response (e.g., "$100" and "$500" for the same metric)
        # Check if numbers contradict each other in the same paragraph
        paragraphs = candidate_response.split("\n\n")
        for para in paragraphs:
            para_lower = para.lower()
            if "total" in para_lower and ("=" in para or "is" in para):
                matches = re.findall(r"total\s*(?:is|=|:)?\s*\$?([\d,]+(?:\.\d+)?)", para_lower)
                unique_totals = set(m.replace(",", "") for m in matches)
                if len(unique_totals) > 1:
                    issues.append(
                        Issue(
                            issue_type="numeric_inconsistency",
                            severity="high",
                            description=f"Multiple conflicting totals stated in the same section: {', '.join(unique_totals)}",
                            suggested_fix="Reconcile calculations and state a single unified total.",
                        )
                    )

        return issues
