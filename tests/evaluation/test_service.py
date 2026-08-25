"""Integration tests for EvaluationService."""
import pytest
from backend.app.evaluation.models import EvaluationStatus
from backend.app.evaluation.service import EvaluationService


@pytest.mark.asyncio
async def test_evaluation_service_pipeline():
    service = EvaluationService()

    goal = "Calculate total quarterly budget and summarize revenue"
    response = "The quarterly total is 25000 + 15000 = 40000. All objectives are completed."
    plan = {"steps": [{"description": "Compute quarterly budget"}]}
    observations = [
        {
            "observation_type": "tool_result",
            "tool_name": "calculator",
            "success": True,
            "output": {"expression": "25000 + 15000", "result": 40000},
        }
    ]

    result = await service.evaluate_task(
        task_id="test-task-123",
        user_goal=goal,
        candidate_response=response,
        plan=plan,
        observations=observations,
    )

    assert result.status == EvaluationStatus.PASS
    assert result.score.overall_score >= 0.70
    assert len(result.verifications) >= 1
    assert result.recommended_action == "approve"
