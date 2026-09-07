"""MemoryService orchestrating database persistence, retrieval, policies, and knowledge indexing."""
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from agent.memory.base import EmbeddingProvider, ScoredMemory, VectorStore
from agent.memory.entry import MemoryEntry
from agent.memory.scoring import MemoryScorer
from agent.memory.types import MemorySourceType, MemoryStatus, MemoryType
from backend.app.core.config import Settings, get_settings
from backend.app.db.models import MemoryDB, MemorySettingsDB
from backend.app.db.repositories.document_chunk_repo import DocumentChunkRepository
from backend.app.db.repositories.memory_repo import MemoryRepository
from backend.app.db.repositories.memory_settings_repo import MemorySettingsRepository
from backend.app.memory.extractor import MemoryCandidate, MemoryExtractor
from backend.app.memory.factory import create_embedding_provider, create_vector_store
from backend.app.memory.knowledge import KnowledgeIndexer, RetrievedChunk
from backend.app.memory.policies import MemoryPolicy
from backend.app.memory.retriever import HybridRetriever

logger = logging.getLogger("nova.memory.service")

# Phase 17: Memory type expiration defaults
MEMORY_EXPIRATION_MAP = {
    "conversational": 1,      # 1 day
    "working": 7,             # 7 days
    "episodic": 90,           # 90 days
    "semantic": None,         # permanent
    "preference": None,       # permanent
    "project": 180,           # 180 days
    "knowledge": 180,         # 180 days
    "procedural": None,       # permanent
}


class MemoryService:
    """Service handling all persistent memory operations, semantic retrieval, and document RAG."""

    def __init__(
        self,
        session: AsyncSession,
        settings: Optional[Settings] = None,
        embedder: Optional[EmbeddingProvider] = None,
        vector_store: Optional[VectorStore] = None,
    ):
        self.session = session
        self.settings = settings or get_settings()
        self.repo = MemoryRepository(session)
        self.settings_repo = MemorySettingsRepository(session)
        self.chunk_repo = DocumentChunkRepository(session)

        self.embedder = embedder or create_embedding_provider(self.settings)
        self.vector_store = vector_store or create_vector_store(session, self.settings)

        self.retriever = HybridRetriever(
            memory_repo=self.repo,
            vector_store=self.vector_store,
            embedder=self.embedder,
        )
        self.knowledge = KnowledgeIndexer(
            session=session,
            embedder=self.embedder,
            chunk_repo=self.chunk_repo,
        )
        self.scorer = MemoryScorer()

    # ─── Settings Operations ──────────────────────────────────────────────────

    async def get_settings(self, user_id: str = "default_user") -> MemorySettingsDB:
        """Get or initialize user memory settings."""
        return await self.settings_repo.get_or_create(user_id)

    async def update_settings(self, user_id: str = "default_user", **fields: Any) -> MemorySettingsDB:
        """Update user memory settings."""
        return await self.settings_repo.update_settings(user_id, **fields)

    # ─── Memory CRUD Operations ───────────────────────────────────────────────

    async def create_memory(
        self,
        content: str,
        user_id: str = "default_user",
        memory_type: str = "semantic",
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        importance: Optional[float] = None,
        confidence: Optional[float] = None,
        source_type: str = "agent_generated",
        source_id: Optional[str] = None,
        source_text: Optional[str] = None,
        meta_info: Optional[Dict[str, Any]] = None,
        expires_days: Optional[int] = None,
        source: str = "api",
    ) -> Optional[MemoryDB]:
        """Validate against policies, check duplicates/conflicts, store MemoryDB, and compute dense embedding."""
        settings = await self.get_settings(user_id)
        if not settings.enabled:
            logger.info(f"Memory creation skipped: memory disabled for user {user_id}")
            return None

        mt_enum = MemoryType(memory_type) if memory_type in [e.value for e in MemoryType] else MemoryType.SEMANTIC
        st_enum = MemorySourceType(source_type) if source_type in [e.value for e in MemorySourceType] else MemorySourceType.AGENT_GENERATED

        candidate = MemoryCandidate(
            content=content,
            memory_type=mt_enum,
            source_type=st_enum,
            importance=importance or 0.7,
            confidence=confidence or 0.8,
        )

        policy_res = MemoryPolicy.evaluate(candidate, settings)
        if not policy_res.allowed:
            logger.warning(f"Memory creation rejected by policy: {policy_res.reason}")
            return None

        clean_content = policy_res.sanitized_content

        # Phase 17: Duplicate detection
        existing = await self.repo.find_similar_content(clean_content, user_id, memory_type=mt_enum.value, limit=3)
        if existing:
            # Check if highly similar - update instead of duplicate
            for ex in existing:
                sim = self._content_similarity(clean_content, ex.content)
                if sim > 0.85:
                    logger.info(f"Updating existing similar memory {ex.id} (sim={sim:.2f})")
                    # If new info has higher confidence or is explicit, supersede old
                    if st_enum == MemorySourceType.USER_EXPLICIT or (confidence or 0.8) >= ex.confidence:
                        await self.repo.supersede(ex.id, user_id)
                        try:
                            await self.vector_store.delete([ex.id])
                        except Exception:
                            pass
                    else:
                        # Skip creating duplicate
                        return None

        # Phase 17: Conflict detection
        conflicts = await self.repo.find_conflicting(clean_content, user_id, memory_type=mt_enum.value)
        for conflict in conflicts:
            if self._is_conflict(clean_content, conflict.content):
                if st_enum == MemorySourceType.USER_EXPLICIT:
                    # Explicit newer info wins - supersede old
                    logger.info(f"Superseding conflicting memory {conflict.id}")
                    await self.repo.supersede(conflict.id, user_id)
                    try:
                        await self.vector_store.delete([conflict.id])
                    except Exception:
                        pass

        # Phase 17: Compute importance level
        calc_importance = candidate.importance
        importance_level = self.scorer.importance_level_from_score(calc_importance)

        # Phase 17: Determine expiration
        exp_days = expires_days
        if exp_days is None and mt_enum.value in MEMORY_EXPIRATION_MAP:
            exp_days = MEMORY_EXPIRATION_MAP[mt_enum.value]
        expires_at = None
        if exp_days and exp_days > 0:
            expires_at = datetime.now(tz=timezone.utc) + timedelta(days=exp_days)

        # Create DB record
        mem_db = await self.repo.create(
            user_id=user_id,
            content=clean_content,
            memory_type=mt_enum.value,
            project_id=project_id,
            conversation_id=conversation_id,
            importance=candidate.importance,
            confidence=candidate.confidence,
            importance_level=importance_level.value,
            source_type=st_enum.value,
            source_id=source_id,
            source_text=source_text,
            expires_at=expires_at,
            meta_info=meta_info,
        )

        # Compute and persist embedding
        try:
            emb_vec = await self.embedder.embed_one(clean_content)
            await self.vector_store.upsert(
                id=mem_db.id,
                vector=emb_vec,
                metadata={
                    "user_id": user_id,
                    "project_id": project_id or "",
                    "memory_type": mt_enum.value,
                    "importance": candidate.importance,
                    "status": MemoryStatus.ACTIVE.value,
                },
            )
        except Exception as e:
            logger.error(f"Failed to generate embedding for memory {mem_db.id}: {e}")

        # Phase 17: Audit log
        await self.repo.log_audit(
            user_id=user_id,
            action="create",
            memory_id=mem_db.id,
            source=source,
            details=f"Type: {mt_enum.value}, Importance: {candidate.importance:.2f}",
        )

        return mem_db

    async def get_memory(self, memory_id: str, user_id: str = "default_user") -> Optional[MemoryDB]:
        """Fetch single memory by ID enforcing user isolation."""
        mem = await self.repo.get_by_id(memory_id, user_id)
        if mem:
            # Phase 17: Increment access count
            await self.repo.increment_access_count(memory_id, user_id)
            # Phase 17: Audit log
            await self.repo.log_audit(
                user_id=user_id,
                action="read",
                memory_id=memory_id,
                source="api",
            )
        return mem

    async def update_memory(
        self,
        memory_id: str,
        user_id: str = "default_user",
        **fields: Any,
    ) -> Optional[MemoryDB]:
        """Update memory fields, increment version, and recompute embedding if content changed."""
        # Phase 17: Increment version
        if "content" in fields and fields["content"]:
            await self.repo.increment_version(memory_id, user_id)

        mem_db = await self.repo.update(memory_id, user_id, **fields)
        if not mem_db:
            return None

        if "content" in fields and fields["content"]:
            try:
                emb_vec = await self.embedder.embed_one(fields["content"])
                await self.vector_store.upsert(
                    id=mem_db.id,
                    vector=emb_vec,
                    metadata={
                        "user_id": user_id,
                        "project_id": mem_db.project_id or "",
                        "memory_type": mem_db.memory_type,
                        "status": mem_db.status,
                    },
                )
            except Exception as e:
                logger.error(f"Failed to update embedding for memory {mem_db.id}: {e}")

        # Phase 17: Audit log
        await self.repo.log_audit(
            user_id=user_id,
            action="update",
            memory_id=mem_db.id,
            source="api",
            details=f"Updated fields: {list(fields.keys())}",
        )

        return mem_db

    async def delete_memory(self, memory_id: str, user_id: str = "default_user", source: str = "api") -> bool:
        """Soft-delete memory and remove from vector store index."""
        deleted = await self.repo.soft_delete(memory_id, user_id)
        if deleted:
            try:
                await self.vector_store.delete([memory_id])
            except Exception as e:
                logger.warning(f"Failed to remove vector on memory delete: {e}")
            # Phase 17: Audit log
            await self.repo.log_audit(
                user_id=user_id,
                action="delete",
                memory_id=memory_id,
                source=source,
            )
        return deleted

    async def list_memories(
        self,
        user_id: str = "default_user",
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        memory_type: Optional[str] = None,
        status: Optional[str] = "active",
        limit: int = 50,
        offset: int = 0,
    ) -> List[MemoryDB]:
        """List memories matching user scope."""
        return await self.repo.list_memories(
            user_id=user_id,
            project_id=project_id,
            conversation_id=conversation_id,
            memory_type=memory_type,
            status=status,
            limit=limit,
            offset=offset,
        )

    async def search_memories(
        self,
        query: str,
        user_id: str = "default_user",
        project_id: Optional[str] = None,
        top_k: int = 8,
    ) -> List[ScoredMemory]:
        """Search memories via hybrid retriever."""
        settings = await self.get_settings(user_id)
        if not settings.enabled:
            return []
        # Phase 17: Audit log
        await self.repo.log_audit(
            user_id=user_id,
            action="search",
            source="api",
            details=f"Query: {query[:100]}",
        )
        return await self.retriever.retrieve(
            query=query,
            user_id=user_id,
            project_id=project_id,
            top_k=top_k,
        )

    # ─── Phase 17: Forget Operations ──────────────────────────────────────────

    async def forget_memory(self, memory_id: str, user_id: str = "default_user") -> bool:
        """Forget a specific memory by ID."""
        return await self.delete_memory(memory_id, user_id, source="forget")

    async def forget_by_topic(self, user_id: str, topic: str) -> int:
        """Forget all memories matching a topic keyword."""
        count = await self.repo.forget_by_topic(user_id, topic)
        await self.repo.log_audit(
            user_id=user_id,
            action="forget",
            source="api",
            details=f"Topic: {topic}, Count: {count}",
        )
        return count

    async def forget_by_project(self, user_id: str, project_id: str) -> int:
        """Forget all memories for a specific project."""
        count = await self.repo.forget_by_project(user_id, project_id)
        await self.repo.log_audit(
            user_id=user_id,
            action="forget",
            source="api",
            details=f"Project: {project_id}, Count: {count}",
        )
        return count

    async def forget_all(self, user_id: str) -> int:
        """Forget all memories for a user."""
        count = await self.repo.forget_all(user_id)
        await self.repo.log_audit(
            user_id=user_id,
            action="forget",
            source="api",
            details=f"Total forgotten: {count}",
        )
        return count

    # ─── Phase 17: Expiration Management ─────────────────────────────────────

    async def expire_memories(self, user_id: Optional[str] = None) -> int:
        """Mark expired memories as expired. Returns count of expired memories."""
        count = await self.repo.expire_memories(user_id)
        if count > 0:
            logger.info(f"Expired {count} memories" + (f" for user {user_id}" if user_id else ""))
        return count

    # ─── Phase 17: Audit Log ──────────────────────────────────────────────────

    async def get_audit_log(
        self,
        user_id: str,
        memory_id: Optional[str] = None,
        action: Optional[str] = None,
        limit: int = 50,
    ) -> list:
        """Retrieve audit log entries for a user."""
        return await self.repo.get_audit_log(user_id, memory_id=memory_id, action=action, limit=limit)

    # ─── Phase 17: Memory Statistics ──────────────────────────────────────────

    async def get_memory_stats(self, user_id: str) -> Dict[str, Any]:
        """Get memory statistics for a user."""
        total = await self.repo.count_user_memories(user_id, status=None)
        active = await self.repo.count_user_memories(user_id, status="active")
        type_counts = await self.repo.get_type_counts(user_id)
        audit_count = len(await self.repo.get_audit_log(user_id, limit=1000))
        return {
            "total_memories": total,
            "active_memories": active,
            "type_distribution": type_counts,
            "audit_events": audit_count,
        }

    # ─── Context Assembly for Agent Loop ──────────────────────────────────────

    async def retrieve_for_context(
        self,
        user_id: str,
        query: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        top_k: int = 5,
    ) -> str:
        """Retrieve memories and format a prompt context injection block."""
        scored = await self.search_memories(
            query=query,
            user_id=user_id,
            project_id=project_id,
            top_k=top_k,
        )
        if not scored:
            return ""

        # Phase 17: Audit retrieval
        for sm in scored:
            await self.repo.log_audit(
                user_id=user_id,
                action="retrieve",
                memory_id=sm.memory.id,
                source="chat",
                details=f"Score: {sm.hybrid_score:.3f}",
            )

        lines = ["<user_memory>"]
        for idx, sm in enumerate(scored, start=1):
            m = sm.memory
            lines.append(f"[{idx}] ({m.memory_type.value.upper()}) {m.content}")
        lines.append("</user_memory>")
        return "\n".join(lines)

    async def retrieve_document_context(
        self,
        user_id: str,
        query: str,
        file_ids: Optional[List[str]] = None,
        top_k: int = 5,
        min_similarity: float = 0.30,
    ) -> List[RetrievedChunk]:
        """Retrieve relevant document chunks for RAG-augmented responses."""
        try:
            chunks = await self.knowledge.search_knowledge(
                query=query,
                user_id=user_id,
                file_ids=file_ids,
                top_k=top_k,
                min_similarity=min_similarity,
            )
            return chunks
        except Exception as e:
            logger.warning(f"Document knowledge retrieval failed: {e}")
            return []

    def format_document_context(self, chunks: List[RetrievedChunk]) -> str:
        """Format retrieved document chunks into a prompt-safe context block."""
        if not chunks:
            return ""
        lines = []
        for idx, chunk in enumerate(chunks, start=1):
            page_str = f" (page {chunk.page_number})" if chunk.page_number else ""
            lines.append(
                f"[Doc {idx}] Source: {chunk.filename}{page_str} "
                f"(relevance: {chunk.similarity_score:.2f})\n{chunk.content}"
            )
        return "\n\n".join(lines)

    # ─── Post-Turn Extraction ─────────────────────────────────────────────────

    async def extract_and_store(
        self,
        user_id: str,
        conversation_turn: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
    ) -> List[str]:
        """Extract candidate memories from a completed conversation turn and persist."""
        settings = await self.get_settings(user_id)
        if not settings.enabled or not settings.automatic_memory:
            return []

        candidates = MemoryExtractor.extract_candidates(conversation_turn)
        stored_ids = []

        for cand in candidates:
            created = await self.create_memory(
                content=cand.content,
                user_id=user_id,
                memory_type=cand.memory_type.value,
                project_id=project_id,
                conversation_id=conversation_id,
                importance=cand.importance,
                confidence=cand.confidence,
                source_type=cand.source_type.value,
                source="chat",
            )
            if created:
                stored_ids.append(created.id)

        return stored_ids

    # ─── Phase 17: Internal Helpers ───────────────────────────────────────────

    @staticmethod
    def _content_similarity(a: str, b: str) -> float:
        """Simple word-overlap similarity for duplicate detection."""
        words_a = set(a.lower().split())
        words_b = set(b.lower().split())
        if not words_a or not words_b:
            return 0.0
        intersection = words_a & words_b
        union = words_a | words_b
        return len(intersection) / len(union) if union else 0.0

    @staticmethod
    def _is_conflict(new_content: str, existing_content: str) -> bool:
        """Detect potential conflict between two memory contents."""
        new_lower = new_content.lower()
        ex_lower = existing_content.lower()
        # Simple negation/preference change detection
        negation_words = ["not", "no longer", "don't", "do not", "instead", "changed to", "now prefer"]
        preference_words = ["prefer", "like", "use", "want", "choose"]
        for neg in negation_words:
            if neg in new_lower:
                for pref in preference_words:
                    if pref in ex_lower and pref in new_lower:
                        return True
        return False
