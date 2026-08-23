"""Tests for MemoryExtractor and MemoryPolicy."""
from agent.memory.types import MemorySourceType, MemoryType
from backend.app.db.models import MemorySettingsDB
from backend.app.memory.extractor import MemoryCandidate, MemoryExtractor
from backend.app.memory.policies import MemoryPolicy


def test_extractor_explicit_trigger():
    text = "Please remember that we are targeting Python 3.12+ for all microservices."
    candidates = MemoryExtractor.extract_candidates(text)
    assert len(candidates) >= 1
    assert "Python 3.12+" in candidates[0].content
    assert candidates[0].source_type == MemorySourceType.USER_EXPLICIT
    assert candidates[0].confidence == 1.0


def test_extractor_preference_trigger():
    text = "I prefer concise bullet-pointed answers without conversational filler."
    candidates = MemoryExtractor.extract_candidates(text)
    assert len(candidates) >= 1
    assert candidates[0].memory_type == MemoryType.PREFERENCE
    assert "concise bullet-pointed" in candidates[0].content


def test_extractor_project_trigger():
    text = "The project uses FastAPI for the backend API and PostgreSQL for persistence."
    candidates = MemoryExtractor.extract_candidates(text)
    assert len(candidates) >= 1
    assert candidates[0].memory_type == MemoryType.PROJECT
    assert "FastAPI" in candidates[0].content


def test_extractor_filters_trivial():
    trivial_samples = ["hello", "thanks", "ok", "sure", "what's the weather", "good morning"]
    for s in trivial_samples:
        candidates = MemoryExtractor.extract_candidates(s)
        assert len(candidates) == 0


def test_policy_evaluation():
    settings_enabled = MemorySettingsDB(user_id="u1", enabled=True, min_importance=0.5, min_confidence=0.6)
    settings_disabled = MemorySettingsDB(user_id="u1", enabled=False)

    cand = MemoryCandidate(
        content="NOVA backend uses FastAPI.",
        memory_type=MemoryType.PROJECT,
        source_type=MemorySourceType.CONVERSATION,
        importance=0.8,
        confidence=0.85,
    )

    # Allowed
    res1 = MemoryPolicy.evaluate(cand, settings_enabled)
    assert res1.allowed is True
    assert res1.sanitized_content == "NOVA backend uses FastAPI."

    # Blocked by disabled setting
    res2 = MemoryPolicy.evaluate(cand, settings_disabled)
    assert res2.allowed is False
    assert "disabled" in res2.reason

    # Blocked by secret
    secret_cand = MemoryCandidate(
        content="My token is sk-1234567890abcdef1234567890abcdef",
        memory_type=MemoryType.SEMANTIC,
        source_type=MemorySourceType.USER_EXPLICIT,
    )
    res3 = MemoryPolicy.evaluate(secret_cand, settings_enabled)
    assert res3.allowed is False
