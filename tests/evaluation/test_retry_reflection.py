"""Tests for RetryController and ReflectionEngine."""
from backend.app.evaluation.models import (
    EvaluationStatus,
    FailureType,
    Issue,
    QualityScore,
)
from backend.app.evaluation.reflection import ReflectionEngine
from backend.app.evaluation.retry import RetryController


def test_retry_controller_limits():
    controller = RetryController(max_agent_retries=3)
    assert controller.should_retry(FailureType.TOOL_ERROR, current_attempt=1) is True
    assert controller.should_retry(FailureType.TOOL_ERROR, current_attempt=3) is False
    assert controller.should_retry(FailureType.PERMISSION_ERROR, current_attempt=1) is False


def test_reflection_engine_pass():
    engine = ReflectionEngine()
    score = QualityScore(overall_score=0.90)
    reflection = engine.reflect([], score, current_attempt=1)
    assert reflection.status == EvaluationStatus.PASS
    assert reflection.can_retry is False


def test_reflection_engine_tool_failure():
    engine = ReflectionEngine()
    score = QualityScore(overall_score=0.50)
    issues = [Issue(issue_type="tool_failure", severity="high", description="Search tool timeout")]
    reflection = engine.reflect(issues, score, current_attempt=1)
    assert reflection.status == EvaluationStatus.FAIL
    assert reflection.failure_type == FailureType.TOOL_ERROR
    assert reflection.can_retry is True
    # Ensure no internal raw CoT is leaked in user visible summary
    assert "thought" not in reflection.user_visible_summary.lower()
