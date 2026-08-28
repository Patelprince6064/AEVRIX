"""Hybrid RAG system combining semantic, keyword, metadata filtering, and reranking."""
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nova.intelligence.hybrid_rag")


class SearchMode(str, Enum):
    SEMANTIC = "semantic"
    KEYWORD = "keyword"
    HYBRID = "hybrid"
    METADATA = "metadata"


@dataclass
class RerankResult:
    chunk_id: str
    document_id: str
    content: str
    semantic_score: float
    keyword_score: float
    metadata_score: float
    final_score: float
    source_type: str = ""
    source_title: str = ""
    chunk_index: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HybridRAGResult:
    query: str
    results: List[RerankResult]
    total_candidates: int
    search_mode: SearchMode
    metadata_filters: Dict[str, Any] = field(default_factory=dict)


class QueryAnalyzer:
    """Analyzes queries to determine optimal retrieval strategy."""

    def analyze(self, query: str) -> Dict[str, Any]:
        lower = query.lower()
        has_code = any(w in lower for w in ["code", "function", "class", "import", "def ", "api", "endpoint"])
        has_question = any(w in lower for w in ["what", "how", "why", "when", "where", "which"])
        has_comparison = any(w in lower for w in ["compare", "difference", "vs", "versus", "better"])
        has_explanation = any(w in lower for w in ["explain", "describe", "why", "how does"])

        is_specific = len(query.split()) <= 5
        is_broad = len(query.split()) > 8

        search_mode = SearchMode.HYBRID
        if is_specific and has_code:
            search_mode = SearchMode.KEYWORD
        elif is_broad or has_explanation:
            search_mode = SearchMode.SEMANTIC

        return {
            "search_mode": search_mode,
            "has_code": has_code,
            "has_question": has_question,
            "has_comparison": has_comparison,
            "is_specific": is_specific,
            "is_broad": is_broad,
        }


class MetadataFilterBuilder:
    """Builds metadata filters for targeted retrieval."""

    def build_filters(
        self,
        project_id: Optional[str] = None,
        user_id: Optional[str] = None,
        source_type: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        tags: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        filters: Dict[str, Any] = {}
        if project_id:
            filters["project_id"] = project_id
        if user_id:
            filters["user_id"] = user_id
        if source_type:
            filters["source_type"] = source_type
        if document_ids:
            filters["document_ids"] = document_ids
        if date_from:
            filters["date_from"] = date_from
        if date_to:
            filters["date_to"] = date_to
        if tags:
            filters["tags"] = tags
        return filters


class Reranker:
    """Reranks retrieved chunks based on multiple relevance signals."""

    def __init__(
        self,
        semantic_weight: float = 0.35,
        keyword_weight: float = 0.20,
        metadata_weight: float = 0.15,
        source_quality_weight: float = 0.15,
        freshness_weight: float = 0.10,
        user_relevance_weight: float = 0.05,
    ):
        self.semantic_weight = semantic_weight
        self.keyword_weight = keyword_weight
        self.metadata_weight = metadata_weight
        self.source_quality_weight = source_quality_weight
        self.freshness_weight = freshness_weight
        self.user_relevance_weight = user_relevance_weight

    def rerank(
        self,
        candidates: List[Dict[str, Any]],
        query: str,
        top_k: int = 10,
    ) -> List[RerankResult]:
        reranked = []
        query_words = set(query.lower().split())

        for cand in candidates:
            content = cand.get("content", "")
            content_words = set(content.lower().split())
            keyword_score = len(query_words & content_words) / len(query_words) if query_words else 0.0

            semantic_score = cand.get("semantic_score", 0.5)

            metadata_score = self._metadata_relevance(cand, query)

            source_quality = cand.get("source_quality", 0.5)

            freshness = cand.get("freshness_score", 0.5)

            user_relevance = 1.0 if cand.get("is_user_owned", False) else 0.5

            final_score = (
                self.semantic_weight * semantic_score
                + self.keyword_weight * keyword_score
                + self.metadata_weight * metadata_score
                + self.source_quality_weight * source_quality
                + self.freshness_weight * freshness
                + self.user_relevance_weight * user_relevance
            )

            reranked.append(RerankResult(
                chunk_id=cand.get("chunk_id", ""),
                document_id=cand.get("document_id", ""),
                content=content,
                semantic_score=semantic_score,
                keyword_score=keyword_score,
                metadata_score=metadata_score,
                final_score=min(1.0, final_score),
                source_type=cand.get("source_type", ""),
                source_title=cand.get("source_title", ""),
                chunk_index=cand.get("chunk_index", 0),
                metadata=cand.get("metadata", {}),
            ))

        reranked.sort(key=lambda x: x.final_score, reverse=True)
        return reranked[:top_k]

    def _metadata_relevance(self, candidate: Dict[str, Any], query: str) -> float:
        score = 0.5
        title = candidate.get("source_title", "").lower()
        if any(word in title for word in query.lower().split()):
            score += 0.2
        section = candidate.get("section", "").lower()
        if any(word in section for word in query.lower().split()):
            score += 0.15
        if candidate.get("is_verified", False):
            score += 0.1
        return min(1.0, score)


class HybridRAGEngine:
    """Main hybrid RAG engine orchestrating search, retrieval, and reranking."""

    def __init__(
        self,
        query_analyzer: Optional[QueryAnalyzer] = None,
        filter_builder: Optional[MetadataFilterBuilder] = None,
        reranker: Optional[Reranker] = None,
    ):
        self.query_analyzer = query_analyzer or QueryAnalyzer()
        self.filter_builder = filter_builder or MetadataFilterBuilder()
        self.reranker = reranker or Reranker()

    async def search(
        self,
        query: str,
        semantic_results: Optional[List[Dict[str, Any]]] = None,
        keyword_results: Optional[List[Dict[str, Any]]] = None,
        project_id: Optional[str] = None,
        user_id: Optional[str] = None,
        source_type: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
        top_k: int = 10,
    ) -> HybridRAGResult:
        analysis = self.query_analyzer.analyze(query)
        filters = self.filter_builder.build_filters(
            project_id=project_id,
            user_id=user_id,
            source_type=source_type,
            document_ids=document_ids,
        )

        merged = self._merge_results(semantic_results or [], keyword_results or [])

        filtered = self._apply_filters(merged, filters)

        reranked = self.reranker.rerank(filtered, query, top_k=top_k)

        return HybridRAGResult(
            query=query,
            results=reranked,
            total_candidates=len(merged),
            search_mode=analysis["search_mode"],
            metadata_filters=filters,
        )

    def _merge_results(
        self,
        semantic: List[Dict[str, Any]],
        keyword: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        seen_ids = set()
        merged = []

        for r in semantic:
            cid = r.get("chunk_id", r.get("id", ""))
            if cid and cid not in seen_ids:
                r["semantic_score"] = r.get("score", r.get("semantic_score", 0.5))
                r["keyword_score"] = 0.0
                merged.append(r)
                seen_ids.add(cid)

        for r in keyword:
            cid = r.get("chunk_id", r.get("id", ""))
            if cid and cid not in seen_ids:
                r["semantic_score"] = r.get("semantic_score", 0.0)
                r["keyword_score"] = r.get("score", 0.8)
                merged.append(r)
                seen_ids.add(cid)
            elif cid in seen_ids:
                for m in merged:
                    if m.get("chunk_id", m.get("id", "")) == cid:
                        m["keyword_score"] = r.get("score", 0.8)
                        break

        return merged

    def _apply_filters(
        self,
        results: List[Dict[str, Any]],
        filters: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        if not filters:
            return results

        filtered = []
        for r in results:
            match = True
            for key, value in filters.items():
                if key == "document_ids":
                    if r.get("document_id") not in value:
                        match = False
                        break
                elif key == "tags":
                    r_tags = set(r.get("metadata", {}).get("tags", []))
                    if not set(value) & r_tags:
                        match = False
                        break
                else:
                    r_val = r.get(key, r.get("metadata", {}).get(key))
                    if r_val is not None and r_val != value:
                        match = False
                        break
            if match:
                filtered.append(r)

        return filtered
