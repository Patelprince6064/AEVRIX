"""Tests for MemoryScorer algorithms."""
from datetime import datetime, timedelta, timezone
from agent.memory.scoring import MemoryScorer
from agent.memory.types import MemorySourceType, MemoryType


def test_importance_scoring():
    # Explicit request should score high
    explicit_score = MemoryScorer.importance_score(
        content="I prefer dark mode.",
        memory_type=MemoryType.PREFERENCE,
        source_type=MemorySourceType.USER_EXPLICIT,
        is_explicit=True,
    )
    assert explicit_score >= 0.85

    # Project and preference memories score higher than working memory
    project_score = MemoryScorer.importance_score(
        content="NOVA backend uses FastAPI with SQLite and PostgreSQL support.",
        memory_type=MemoryType.PROJECT,
    )
    working_score = MemoryScorer.importance_score(
        content="temporary row count",
        memory_type=MemoryType.WORKING,
    )
    assert project_score > working_score
    assert working_score <= 0.35


def test_confidence_from_source():
    assert MemoryScorer.confidence_from_source(MemorySourceType.USER_EXPLICIT) == 1.0
    assert MemoryScorer.confidence_from_source(MemorySourceType.DOCUMENT) == 0.90
    assert MemoryScorer.confidence_from_source(MemorySourceType.AGENT_GENERATED) == 0.70


def test_recency_scoring():
    now = datetime.now(tz=timezone.utc)
    recent = MemoryScorer.recency_score(last_accessed_at=now, now=now)
    assert recent == 1.0

    older = MemoryScorer.recency_score(
        last_accessed_at=now - timedelta(days=30),
        decay_half_life_days=30.0,
        now=now,
    )
    assert 0.49 <= older <= 0.51  # ~0.5 after one half-life

    much_older = MemoryScorer.recency_score(
        last_accessed_at=now - timedelta(days=120),
        decay_half_life_days=30.0,
        now=now,
    )
    assert much_older < older


def test_hybrid_scoring():
    h_score = MemoryScorer.hybrid_score(
        semantic_score=0.9,
        keyword_score=1.0,
        importance=0.8,
        confidence=0.9,
        recency=0.7,
        scope_match=1.0,
    )
    assert 0.0 <= h_score <= 1.0
    assert h_score > 0.75
