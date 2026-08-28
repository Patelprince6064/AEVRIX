"""Context ranking and prioritization."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from backend.app.intelligence.relevance import RelevanceScorer


class ContextPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class RankedContext:
    content: str
    source: str
    priority: ContextPriority
    relevance_score: float
    category: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class ContextRanker:
    """Ranks and prioritizes context items for assembly."""

    PRIORITY_MAP = {
        "system_instructions": ContextPriority.CRITICAL,
        "security_constraints": ContextPriority.CRITICAL,
        "current_user_request": ContextPriority.CRITICAL,
        "current_task_state": ContextPriority.HIGH,
        "explicit_user_instructions": ContextPriority.HIGH,
        "relevant_project_context": ContextPriority.HIGH,
        "relevant_memories": ContextPriority.MEDIUM,
        "relevant_documents": ContextPriority.MEDIUM,
        "previous_task_outcomes": ContextPriority.MEDIUM,
        "conversation_history": ContextPriority.LOW,
        "general_knowledge": ContextPriority.LOW,
    }

    def __init__(self, scorer: Optional[RelevanceScorer] = None):
        self.scorer = scorer or RelevanceScorer()

    def rank_context(
        self,
        items: List[Dict[str, Any]],
        current_project_id: Optional[str] = None,
    ) -> List[RankedContext]:
        ranked = []
        for item in items:
            category = item.get("category", "general_knowledge")
            content = item.get("content", "")
            source = item.get("source", "unknown")
            metadata = item.get("metadata", {})

            priority = self.PRIORITY_MAP.get(category, ContextPriority.LOW)

            relevance = self.scorer.score(
                semantic_similarity=item.get("semantic_score", 0.5),
                keyword_overlap=item.get("keyword_score", 0.3),
                recency_factor=item.get("recency_factor", 0.5),
                source_quality=item.get("source_quality", 0.5),
                user_relevance=1.0 if item.get("user_id") else 0.5,
                project_relevance=1.0 if current_project_id and item.get("project_id") == current_project_id else 0.3,
            )

            priority_bonus = {
                ContextPriority.CRITICAL: 0.3,
                ContextPriority.HIGH: 0.15,
                ContextPriority.MEDIUM: 0.0,
                ContextPriority.LOW: -0.1,
            }.get(priority, 0.0)

            final_score = min(1.0, relevance.score + priority_bonus)

            ranked.append(RankedContext(
                content=content,
                source=source,
                priority=priority,
                relevance_score=final_score,
                category=category,
                metadata=metadata,
            ))

        ranked.sort(key=lambda x: x.relevance_score, reverse=True)
        return ranked

    def deduplicate(
        self,
        ranked: List[RankedContext],
        similarity_threshold: float = 0.85,
    ) -> List[RankedContext]:
        if not ranked:
            return []

        deduped: List[RankedContext] = [ranked[0]]

        for item in ranked[1:]:
            is_duplicate = False
            for existing in deduped:
                if self._simple_overlap(item.content, existing.content) > similarity_threshold:
                    is_duplicate = True
                    break
            if not is_duplicate:
                deduped.append(item)

        return deduped

    def _simple_overlap(self, text_a: str, text_b: str) -> float:
        words_a = set(text_a.lower().split())
        words_b = set(text_b.lower().split())
        if not words_a or not words_b:
            return 0.0
        intersection = words_a & words_b
        union = words_a | words_b
        return len(intersection) / len(union) if union else 0.0

    def filter_by_relevance(
        self,
        ranked: List[RankedContext],
        min_score: float = 0.3,
    ) -> List[RankedContext]:
        return [r for r in ranked if r.relevance_score >= min_score]
