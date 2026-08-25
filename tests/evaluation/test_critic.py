"""Tests for Critic defect detection."""
from backend.app.evaluation.critic import Critic
from backend.app.evaluation.models import Evidence, EvidenceType, Requirement


def test_critic_detects_empty_response():
    issues = Critic.critique("", [], [])
    assert len(issues) >= 1
    assert issues[0].issue_type == "empty_response"
    assert issues[0].severity == "critical"


def test_critic_detects_missing_requirements():
    reqs = [
        Requirement(description="Provide export file", requirement_type="artifact", required=True, status="missing")
    ]
    issues = Critic.critique("Here is the answer without file.", [], reqs)
    assert any(i.issue_type == "missing_requirement" for i in issues)


def test_critic_detects_placeholders():
    issues = Critic.critique("The API key should be [INSERT_KEY_HERE].", [], [])
    assert any(i.issue_type == "unresolved_placeholder" for i in issues)
