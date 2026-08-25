"""Reflection engine for safe post-execution diagnostic and recovery formulation."""
from typing import List, Optional

from backend.app.evaluation.models import (
    EvaluationStatus,
    FailureType,
    Issue,
    QualityScore,
    ReflectionOutput,
)
from backend.app.evaluation.retry import RetryController


class ReflectionEngine:
    """Produces structured, auditable reflections to trigger automated recovery without leaking raw chain-of-thought."""

    def __init__(self, retry_controller: Optional[RetryController] = None):
        self.retry_controller = retry_controller or RetryController()

    def reflect(
        self,
        issues: List[Issue],
        score: QualityScore,
        current_attempt: int = 1,
    ) -> ReflectionOutput:
        """Analyze detected issues and formulate structured recovery action."""
        if not issues and score.overall_score >= 0.70:
            return ReflectionOutput(
                status=EvaluationStatus.PASS,
                problem_summary="No defects detected; response meets quality standards.",
                failure_type=FailureType.TOOL_ERROR,
                recommended_action="Approve final response.",
                severity="none",
                can_retry=False,
                user_visible_summary="Verification completed successfully.",
            )

        # Determine most severe issue
        critical_issues = [i for i in issues if i.severity == "critical"]
        high_issues = [i for i in issues if i.severity == "high"]
        primary_issue = critical_issues[0] if critical_issues else (high_issues[0] if high_issues else (issues[0] if issues else None))

        if not primary_issue:
            status = EvaluationStatus.NEEDS_REVISION if score.overall_score < 0.65 else EvaluationStatus.PASS
            return ReflectionOutput(
                status=status,
                problem_summary="Score below target threshold.",
                failure_type=FailureType.VERIFICATION_FAILURE,
                recommended_action="Enhance response completeness and verified details.",
                severity="low",
                can_retry=self.retry_controller.should_retry(FailureType.VERIFICATION_FAILURE, current_attempt),
                user_visible_summary="Refining response for completeness.",
            )

        # Map primary issue to FailureType
        issue_type = primary_issue.issue_type
        if issue_type in ("tool_failure",):
            failure_type = FailureType.TOOL_ERROR
            user_msg = "Retrying tool execution to resolve error."
        elif issue_type in ("code_execution_failure",):
            failure_type = FailureType.CODE_ERROR
            user_msg = "Debugging script and re-executing in sandbox."
        elif issue_type in ("contradiction", "numeric_inconsistency"):
            failure_type = FailureType.CONTRADICTION
            user_msg = "Reconciling calculations for accuracy."
        elif issue_type in ("missing_requirement", "insufficient_detail", "empty_response"):
            failure_type = FailureType.MISSING_INFORMATION
            user_msg = "Completing unfulfilled requirements."
        elif issue_type in ("unresolved_placeholder", "unverified_success_claim"):
            failure_type = FailureType.VALIDATION_ERROR
            user_msg = "Fixing output validation issues."
        else:
            failure_type = FailureType.VERIFICATION_FAILURE
            user_msg = "Correcting output based on self-evaluation check."

        can_retry = self.retry_controller.should_retry(failure_type, current_attempt)
        recommended_strategy = self.retry_controller.get_recovery_strategy(failure_type)

        return ReflectionOutput(
            status=EvaluationStatus.FAIL if primary_issue.severity in ("critical", "high") else EvaluationStatus.NEEDS_REVISION,
            problem_summary=primary_issue.description,
            failure_type=failure_type,
            recommended_action=f"{primary_issue.suggested_fix or recommended_strategy}",
            severity=primary_issue.severity,
            can_retry=can_retry,
            user_visible_summary=user_msg,
        )
