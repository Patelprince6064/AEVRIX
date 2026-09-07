"""Memory scoring algorithms for importance, confidence, recency, and hybrid ranking."""
import math
from datetime import datetime, timezone
from typing import Optional

from agent.memory.types import MemoryImportance, MemorySourceType, MemoryType


class MemoryScorer:
    """Computes relevance, importance, confidence, and hybrid ranking scores."""

    @staticmethod
    def importance_score(
        content: str,
        memory_type: MemoryType,
        source_type: MemorySourceType = MemorySourceType.AGENT_GENERATED,
        is_explicit: bool = False,
    ) -> float:
        """Calculate intrinsic importance score for a memory (0.0 to 1.0)."""
        if is_explicit or source_type == MemorySourceType.USER_EXPLICIT:
            base = 0.90
        else:
            base_map = {
                MemoryType.PREFERENCE: 0.80,
                MemoryType.PROJECT: 0.75,
                MemoryType.PROCEDURAL: 0.70,
                MemoryType.KNOWLEDGE: 0.70,
                MemoryType.SEMANTIC: 0.65,
                MemoryType.EPISODIC: 0.50,
                MemoryType.CONVERSATIONAL: 0.40,
                MemoryType.WORKING: 0.25,
            }
            base = base_map.get(memory_type, 0.50)

        # Content length modifier (very short snippets like "ok" get penalized)
        content_len = len(content.strip())
        if content_len < 10:
            base -= 0.20
        elif content_len > 60:
            base += 0.05

        return max(0.0, min(1.0, round(base, 2)))

    @staticmethod
    def importance_level_from_score(importance: float) -> MemoryImportance:
        """Map numeric importance score to importance level."""
        if importance >= 0.85:
            return MemoryImportance.CRITICAL
        elif importance >= 0.65:
            return MemoryImportance.HIGH
        elif importance >= 0.40:
            return MemoryImportance.MEDIUM
        else:
            return MemoryImportance.LOW

    @staticmethod
    def confidence_from_source(source_type: MemorySourceType) -> float:
        """Derive default confidence score from provenance source."""
        source_confidence_map = {
            MemorySourceType.USER_EXPLICIT: 1.0,
            MemorySourceType.DOCUMENT: 0.90,
            MemorySourceType.CONVERSATION: 0.80,
            MemorySourceType.MESSAGE: 0.80,
            MemorySourceType.WEB_SOURCE: 0.75,
            MemorySourceType.AGENT_GENERATED: 0.70,
            MemorySourceType.SKILL: 0.80,
            MemorySourceType.WORKFLOW: 0.80,
            MemorySourceType.SYSTEM: 0.85,
        }
        return source_confidence_map.get(source_type, 0.70)

    @staticmethod
    def recency_score(
        last_accessed_at: Optional[datetime],
        created_at: Optional[datetime] = None,
        decay_half_life_days: float = 30.0,
        now: Optional[datetime] = None,
    ) -> float:
        """Calculate exponential recency decay score between 0.0 and 1.0."""
        ref_time = last_accessed_at or created_at
        if not ref_time:
            return 0.5

        current_time = now or datetime.now(tz=timezone.utc)
        if ref_time.tzinfo is None:
            ref_time = ref_time.replace(tzinfo=timezone.utc)
        if current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=timezone.utc)

        elapsed_days = max(0.0, (current_time - ref_time).total_seconds() / 86400.0)
        # Exponential decay: e^(-lambda * t) where lambda = ln(2) / half_life
        decay_lambda = math.log(2) / max(1.0, decay_half_life_days)
        score = math.exp(-decay_lambda * elapsed_days)
        return max(0.0, min(1.0, round(score, 4)))

    @staticmethod
    def access_frequency_score(
        access_count: int,
        max_expected: int = 20,
    ) -> float:
        """Score based on how frequently a memory has been accessed (0.0 to 1.0)."""
        if access_count <= 0:
            return 0.3
        # Logarithmic scaling: diminishing returns for very high access counts
        score = min(1.0, math.log(1 + access_count) / math.log(1 + max_expected))
        return max(0.0, min(1.0, round(score, 4)))

    @staticmethod
    def hybrid_score(
        semantic_score: float,
        keyword_score: float,
        importance: float,
        confidence: float,
        recency: float,
        scope_match: float = 1.0,
        access_frequency: float = 0.0,
        semantic_weight: float = 0.40,
        keyword_weight: float = 0.12,
        importance_weight: float = 0.15,
        confidence_weight: float = 0.10,
        recency_weight: float = 0.10,
        scope_weight: float = 0.05,
        access_weight: float = 0.08,
    ) -> float:
        """Compute composite hybrid score for ranking memories."""
        composite = (
            semantic_score * semantic_weight
            + keyword_score * keyword_weight
            + importance * importance_weight
            + confidence * confidence_weight
            + recency * recency_weight
            + scope_match * scope_weight
            + access_frequency * access_weight
        )
        return max(0.0, min(1.0, round(composite, 4)))
