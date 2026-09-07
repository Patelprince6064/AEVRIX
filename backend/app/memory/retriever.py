"""Hybrid retrieval combining dense vector search, sparse keyword search, recency, access frequency, and scope scoring."""
import logging
from typing import Dict, List, Optional

from agent.memory.base import EmbeddingProvider, ScoredMemory, VectorStore
from agent.memory.entry import MemoryEntry, MemorySource
from agent.memory.manager import RetrievalWeights
from agent.memory.scoring import MemoryScorer
from agent.memory.types import MemorySourceType, MemoryStatus, MemoryType
from backend.app.db.models import MemoryDB
from backend.app.db.repositories.memory_repo import MemoryRepository

logger = logging.getLogger("nova.memory.retriever")


class HybridRetriever:
    """Combines vector similarity search with SQL keyword queries, access frequency, and composite ranking."""

    def __init__(
        self,
        memory_repo: MemoryRepository,
        vector_store: VectorStore,
        embedder: EmbeddingProvider,
        scorer: Optional[MemoryScorer] = None,
        weights: Optional[RetrievalWeights] = None,
    ):
        self.repo = memory_repo
        self.vector_store = vector_store
        self.embedder = embedder
        self.scorer = scorer or MemoryScorer()
        self.weights = weights or RetrievalWeights()

    def _db_to_entry(self, db_mem: MemoryDB) -> MemoryEntry:
        """Convert MemoryDB to decoupled MemoryEntry."""
        sources = [
            MemorySource(
                id=s.id,
                memory_id=s.memory_id,
                source_type=MemorySourceType(s.source_type) if s.source_type in [e.value for e in MemorySourceType] else MemorySourceType.AGENT_GENERATED,
                source_id=s.source_id,
                source_text=s.source_text,
                created_at=s.created_at,
            )
            for s in getattr(db_mem, "sources", [])
        ]
        return MemoryEntry(
            id=db_mem.id,
            user_id=db_mem.user_id,
            project_id=db_mem.project_id,
            conversation_id=db_mem.conversation_id,
            memory_type=MemoryType(db_mem.memory_type) if db_mem.memory_type in [e.value for e in MemoryType] else MemoryType.SEMANTIC,
            content=db_mem.content,
            summary=db_mem.summary,
            importance=db_mem.importance,
            confidence=db_mem.confidence,
            status=MemoryStatus(db_mem.status) if db_mem.status in [e.value for e in MemoryStatus] else MemoryStatus.ACTIVE,
            created_at=db_mem.created_at,
            updated_at=db_mem.updated_at,
            last_accessed_at=db_mem.last_accessed_at,
            expires_at=db_mem.expires_at,
            sources=sources,
            version=getattr(db_mem, "version", 1) or 1,
            access_count=getattr(db_mem, "access_count", 0) or 0,
        )

    async def retrieve(
        self,
        query: str,
        user_id: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        top_k: int = 8,
        min_hybrid_score: float = 0.35,
    ) -> List[ScoredMemory]:
        """Perform hybrid retrieval for relevant user memories."""
        clean_query = query.strip()
        if not clean_query:
            return []

        # 1. Vector Search
        query_vec = await self.embedder.embed_one(clean_query)
        vector_results = await self.vector_store.search(
            query_vector=query_vec,
            limit=top_k * 2,
            filter_metadata={"user_id": user_id},
        )
        semantic_map: Dict[str, float] = {r.id: r.score for r in vector_results}

        # 2. Keyword Search
        keyword_rows = await self.repo.search_keyword(
            query=clean_query,
            user_id=user_id,
            project_id=project_id,
            conversation_id=conversation_id,
            limit=top_k * 2,
        )
        keyword_ids = {r.id for r in keyword_rows}

        # 3. Aggregate all candidate memory IDs
        candidate_ids = set(semantic_map.keys()) | keyword_ids
        scored: List[ScoredMemory] = []
        w = self.weights

        for mem_id in candidate_ids:
            db_mem = await self.repo.get_by_id(mem_id, user_id=user_id)
            if not db_mem or db_mem.status != "active":
                continue

            entry = self._db_to_entry(db_mem)
            if entry.is_expired():
                continue

            sem_score = semantic_map.get(mem_id, 0.0)
            kw_score = 1.0 if mem_id in keyword_ids else 0.0

            # Scope bonus
            scope_score = 1.0
            if project_id and entry.project_id == project_id:
                scope_score = 1.25
            elif project_id and entry.project_id and entry.project_id != project_id:
                scope_score = 0.25

            rec_score = self.scorer.recency_score(
                last_accessed_at=entry.last_accessed_at,
                created_at=entry.created_at,
            )

            # Phase 17: Access frequency scoring
            freq_score = self.scorer.access_frequency_score(
                access_count=entry.access_count,
            )

            h_score = self.scorer.hybrid_score(
                semantic_score=sem_score,
                keyword_score=kw_score,
                importance=entry.importance,
                confidence=entry.confidence,
                recency=rec_score,
                scope_match=scope_score,
                access_frequency=freq_score,
                semantic_weight=w.semantic,
                keyword_weight=w.keyword,
                importance_weight=w.importance,
                confidence_weight=w.confidence,
                recency_weight=w.recency,
                scope_weight=w.scope_match,
            )

            if h_score >= min_hybrid_score:
                scored.append(
                    ScoredMemory(
                        memory=entry,
                        semantic_score=sem_score,
                        keyword_score=kw_score,
                        hybrid_score=h_score,
                        recency_score=rec_score,
                        scope_match=scope_score,
                    )
                )

        scored.sort(key=lambda sm: sm.hybrid_score, reverse=True)
        return scored[:top_k]
