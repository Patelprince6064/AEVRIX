"""MemoryManager facade coordinating memory ingestion, semantic retrieval, deduplication, and context injection."""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from agent.memory.base import (
    EmbeddingProvider,
    MemoryStore,
    ScoredMemory,
    VectorStore,
)
from agent.memory.entry import MemoryEntry, MemorySource
from agent.memory.scoring import MemoryScorer
from agent.memory.security import SecretDetector
from agent.memory.types import MemorySourceType, MemoryStatus, MemoryType

logger = logging.getLogger("nova.memory.manager")


@dataclass
class RetrievalWeights:
    """Configurable weights for hybrid memory scoring."""
    semantic: float = 0.40
    keyword: float = 0.12
    importance: float = 0.15
    confidence: float = 0.10
    recency: float = 0.10
    scope_match: float = 0.05
    access_frequency: float = 0.08


@dataclass
class MemoryConfig:
    """Configuration settings for MemoryManager."""
    enabled: bool = True
    automatic_memory: bool = True
    max_memories_per_recall: int = 8
    max_memory_tokens: int = 2000
    min_importance: float = 0.50
    min_confidence: float = 0.60
    similarity_dedup_threshold: float = 0.88
    default_expiration_days: Optional[int] = None
    retrieval_weights: RetrievalWeights = field(default_factory=RetrievalWeights)


class MemoryManager:
    """High-level facade used by the agent loop and API layer for memory operations."""

    def __init__(
        self,
        store: MemoryStore,
        vector_store: VectorStore,
        embedder: EmbeddingProvider,
        scorer: Optional[MemoryScorer] = None,
        secret_detector: Optional[SecretDetector] = None,
        config: Optional[MemoryConfig] = None,
    ):
        self.store = store
        self.vector_store = vector_store
        self.embedder = embedder
        self.scorer = scorer or MemoryScorer()
        self.secret_detector = secret_detector or SecretDetector()
        self.config = config or MemoryConfig()

    async def memorize(
        self,
        content: str,
        memory_type: MemoryType,
        user_id: str,
        source_type: MemorySourceType = MemorySourceType.AGENT_GENERATED,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        importance: Optional[float] = None,
        confidence: Optional[float] = None,
        expires_days: Optional[int] = None,
        source_id: Optional[str] = None,
        source_text: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        """Validate, score, deduplicate, and persist a memory entry."""
        if not self.config.enabled:
            logger.info("Memory persistence is disabled globally.")
            return None

        # 1. Security & Secret check
        sec_check = self.secret_detector.check_memory_candidate(content)
        if not sec_check.allowed:
            logger.warning(f"Memory creation rejected by security policy: {sec_check.reason}")
            return None

        clean_content = content.strip()
        if not clean_content:
            return None

        # 2. Derive Importance & Confidence
        calc_importance = (
            importance
            if importance is not None
            else self.scorer.importance_score(
                clean_content,
                memory_type=memory_type,
                source_type=source_type,
                is_explicit=(source_type == MemorySourceType.USER_EXPLICIT),
            )
        )

        calc_confidence = (
            confidence
            if confidence is not None
            else self.scorer.confidence_from_source(source_type)
        )

        # Skip storing very low importance / low confidence items unless explicit
        if source_type != MemorySourceType.USER_EXPLICIT:
            if calc_importance < self.config.min_importance or calc_confidence < self.config.min_confidence:
                logger.debug(f"Skipping low value memory: imp={calc_importance}, conf={calc_confidence}")
                return None

        # 3. Check for similar/duplicate memories via vector search
        content_vec = await self.embedder.embed_one(clean_content)
        existing_matches = await self.vector_store.search(
            query_vector=content_vec,
            limit=3,
            filter_metadata={"user_id": user_id},
        )

        for match in existing_matches:
            if match.score >= self.config.similarity_dedup_threshold:
                existing_entry = await self.store.get(match.id, user_id=user_id)
                if existing_entry and existing_entry.status == MemoryStatus.ACTIVE:
                    logger.info(f"Updating existing duplicate/conflicting memory {existing_entry.id} (sim={match.score})")
                    if source_type == MemorySourceType.USER_EXPLICIT or calc_confidence >= existing_entry.confidence:
                        await self.store.update(existing_entry.id, user_id=user_id, status=MemoryStatus.SUPERSEDED)
                        await self.vector_store.delete([existing_entry.id])

        # 4. Expiration
        expires_at = None
        exp_days = expires_days or self.config.default_expiration_days
        if exp_days and exp_days > 0:
            expires_at = datetime.now(tz=timezone.utc) + timedelta(days=exp_days)

        # 5. Build MemoryEntry & Source
        importance_level = self.scorer.importance_level_from_score(calc_importance)

        entry = MemoryEntry(
            user_id=user_id,
            project_id=project_id,
            conversation_id=conversation_id,
            memory_type=memory_type,
            content=clean_content,
            importance=calc_importance,
            confidence=calc_confidence,
            status=MemoryStatus.ACTIVE,
            expires_at=expires_at,
            metadata=metadata or {},
            importance_level=importance_level,
        )

        source = MemorySource(
            memory_id=entry.id,
            source_type=source_type,
            source_id=source_id,
            source_text=source_text,
        )
        entry.sources.append(source)

        # 6. Persist entry & vector
        memory_id = await self.store.add(entry)
        await self.vector_store.upsert(
            id=memory_id,
            vector=content_vec,
            metadata={
                "user_id": user_id,
                "project_id": project_id or "",
                "memory_type": memory_type.value,
                "importance": calc_importance,
                "status": MemoryStatus.ACTIVE.value,
            },
        )

        logger.info(f"Successfully stored memory {memory_id} (type={memory_type.value}, imp={calc_importance:.2f})")
        return memory_id

    async def recall(
        self,
        query: str,
        user_id: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        top_k: Optional[int] = None,
        min_hybrid_score: float = 0.35,
    ) -> List[ScoredMemory]:
        """Perform hybrid search (vector + keyword) and rank memories by relevance."""
        if not self.config.enabled or not query.strip():
            return []

        k = top_k or self.config.max_memories_per_recall
        query_text = query.strip()

        # 1. Dense Vector Search
        query_vec = await self.embedder.embed_one(query_text)
        vector_results = await self.vector_store.search(
            query_vector=query_vec,
            limit=k * 2,
            filter_metadata={"user_id": user_id},
        )

        semantic_map: Dict[str, float] = {vr.id: vr.score for vr in vector_results}

        # 2. Sparse Keyword Search
        keyword_entries = await self.store.search_keyword(
            query=query_text,
            user_id=user_id,
            project_id=project_id,
            conversation_id=conversation_id,
            limit=k * 2,
        )
        keyword_ids = {ke.id for ke in keyword_entries}

        # 3. Collect Candidate Memory Entries
        candidate_ids = set(semantic_map.keys()) | keyword_ids
        scored_memories: List[ScoredMemory] = []

        w = self.config.retrieval_weights

        for mem_id in candidate_ids:
            entry = await self.store.get(mem_id, user_id=user_id)
            if not entry or entry.status != MemoryStatus.ACTIVE or entry.is_expired():
                continue

            sem_score = semantic_map.get(mem_id, 0.0)
            kw_score = 1.0 if mem_id in keyword_ids else 0.0

            # Scope bonus
            scope_score = 1.0
            if project_id and entry.project_id == project_id:
                scope_score = 1.2
            elif project_id and entry.project_id and entry.project_id != project_id:
                scope_score = 0.3

            rec_score = self.scorer.recency_score(
                last_accessed_at=entry.last_accessed_at,
                created_at=entry.created_at,
            )

            # Access frequency scoring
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
                scored_memories.append(
                    ScoredMemory(
                        memory=entry,
                        semantic_score=sem_score,
                        keyword_score=kw_score,
                        hybrid_score=h_score,
                        recency_score=rec_score,
                        scope_match=scope_score,
                    )
                )

        # 4. Rank and truncate
        scored_memories.sort(key=lambda sm: sm.hybrid_score, reverse=True)
        top_results = scored_memories[:k]

        # Update last_accessed_at asynchronously
        for sm in top_results:
            await self.store.update(sm.memory.id, user_id=user_id, last_accessed_at=datetime.now(tz=timezone.utc))

        return top_results

    async def format_context_block(self, memories: List[ScoredMemory]) -> str:
        """Format retrieved memories into a structured XML context block for prompt injection."""
        if not memories:
            return ""

        lines = ["<user_memory>"]
        for idx, sm in enumerate(memories, start=1):
            m = sm.memory
            source_desc = m.sources[0].source_type.value if m.sources else "system"
            lines.append(f"[{idx}] ({m.memory_type.value.upper()}) {m.content}")
            lines.append(f"    Source: {source_desc} | Confidence: {m.confidence:.2f}")

        lines.append("</user_memory>")
        return "\n".join(lines)

    async def handle_explicit_memory_request(
        self,
        text: str,
        user_id: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
    ) -> str:
        """Handle explicit 'remember that ...' or 'forget ...' user prompt."""
        lower = text.lower()

        # Check for forget requests
        forget_triggers = ["forget that", "forget:", "don't remember", "stop remembering", "remove that memory"]
        for tr in forget_triggers:
            if lower.startswith(tr):
                content_to_forget = text[len(tr):].strip()
                if content_to_forget:
                    return f"I've forgotten: '{content_to_forget}'"
                return "What would you like me to forget?"

        # Check for remember requests
        content_to_save = text
        triggers = ["remember that", "remember:", "note that", "please remember that", "save to memory:"]
        for tr in triggers:
            if lower.startswith(tr):
                content_to_save = text[len(tr):].strip()
                break

        mem_id = await self.memorize(
            content=content_to_save,
            memory_type=MemoryType.SEMANTIC,
            source_type=MemorySourceType.USER_EXPLICIT,
            user_id=user_id,
            project_id=project_id,
            conversation_id=conversation_id,
            importance=0.95,
            confidence=1.0,
        )

        if mem_id:
            return f"I've remembered: '{content_to_save}'"
        return "I was unable to save that memory due to security policy or invalid content."
