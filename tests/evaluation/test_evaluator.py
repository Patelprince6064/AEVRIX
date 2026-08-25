"""Tests for TaskEvaluator requirement extraction and verification."""
from backend.app.evaluation.evaluator import TaskEvaluator
from backend.app.evaluation.models import Evidence, EvidenceType


def test_extract_requirements():
    goal = "Calculate the average temperature and export csv file with references"
    plan = {"steps": [{"description": "Fetch weather data"}, {"description": "Calculate averages"}]}

    reqs = TaskEvaluator.extract_requirements(goal, plan)
    assert len(reqs) >= 4

    types = [r.requirement_type for r in reqs]
    assert "calculation" in types
    assert "artifact" in types
    assert "citation" in types


def test_evaluate_requirements():
    reqs = TaskEvaluator.extract_requirements("Calculate 10 + 20 and print result")
    evidence = [Evidence(evidence_type=EvidenceType.CALCULATION, content="10 + 20 = 30", confidence=1.0)]

    evaluated = TaskEvaluator.evaluate_requirements(reqs, "The result is 30.", evidence)
    assert all(r.status == "satisfied" for r in evaluated)
