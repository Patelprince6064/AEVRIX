"""Relevance scoring for context items."""
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class RelevanceScore:
    score: float
    semantic_similarity: float = 0.0
    keyword_overlap: float = 0.0
    recency_factor: float = 0.0
    source_quality: float = 0.0
    user_relevance: float = 0.0
    project_relevance: float = 0.0


class RelevanceScorer:
    """Scores relevance of context items against a query and user context."""

    def __init__(
        self,
        semantic_weight: float = 0.35,
        keyword_weight: float = 0.15,
        recency_weight: float = 0.10,
        source_quality_weight: float = 0.15,
        user_relevance_weight: float = 0.15,
        project_relevance_weight: float = 0.10,
    ):
        self.semantic_weight = semantic_weight
        self.keyword_weight = keyword_weight
        self.recency_weight = recency_weight
        self.source_quality_weight = source_quality_weight
        self.user_relevance_weight = user_relevance_weight
        self.project_relevance_weight = project_relevance_weight

    def score(
        self,
        semantic_similarity: float,
        keyword_overlap: float,
        recency_factor: float = 0.5,
        source_quality: float = 0.5,
        user_relevance: float = 0.5,
        project_relevance: float = 0.5,
    ) -> RelevanceScore:
        total = (
            self.semantic_weight * semantic_similarity
            + self.keyword_weight * keyword_overlap
            + self.recency_weight * recency_factor
            + self.source_quality_weight * source_quality
            + self.user_relevance_weight * user_relevance
            + self.project_relevance_weight * project_relevance
        )
        return RelevanceScore(
            score=min(total, 1.0),
            semantic_similarity=semantic_similarity,
            keyword_overlap=keyword_overlap,
            recency_factor=recency_factor,
            source_quality=source_quality,
            user_relevance=user_relevance,
            project_relevance=project_relevance,
        )

    def keyword_overlap_score(self, query: str, text: str) -> float:
        query_words = set(query.lower().split())
        text_words = set(text.lower().split())
        if not query_words:
            return 0.0
        overlap = query_words & text_words
        return len(overlap) / len(query_words)

    def recency_score(self, hours_old: float) -> float:
        if hours_old < 1:
            return 1.0
        if hours_old < 24:
            return 0.9
        if hours_old < 168:
            return 0.7
        if hours_old < 720:
            return 0.5
        return 0.3

    def rank_items(
        self,
        query: str,
        items: List[dict],
        current_project_id: Optional[str] = None,
    ) -> List[dict]:
        scored = []
        for item in items:
            text = item.get("text", "")
            semantic = item.get("semantic_score", 0.5)
            kw = self.keyword_overlap_score(query, text)
            recency = item.get("recency_hours", 100)
            quality = item.get("source_quality", 0.5)
            user_rel = 1.0 if item.get("user_id") else 0.5
            proj_rel = 1.0 if current_project_id and item.get("project_id") == current_project_id else 0.3

            rs = self.score(
                semantic_similarity=semantic,
                keyword_overlap=kw,
                recency_factor=self.recency_score(recency),
                source_quality=quality,
                user_relevance=user_rel,
                project_relevance=proj_rel,
            )
            item["_relevance_score"] = rs.score
            scored.append(item)

        scored.sort(key=lambda x: x.get("_relevance_score", 0), reverse=True)
        return scored
