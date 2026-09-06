"""MemoryService orchestrating database persistence, retrieval, policies, and knowledge indexing."""
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from agent.memory.base import EmbeddingProvider, ScoredMemory, VectorStore
from agent.memory.entry import MemoryEntry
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
    ) -> Optional[MemoryDB]:
        """Validate against policies, store MemoryDB, and compute dense embedding."""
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

        # Create DB record
        mem_db = await self.repo.create(
            user_id=user_id,
            content=clean_content,
            memory_type=mt_enum.value,
            project_id=project_id,
            conversation_id=conversation_id,
            importance=candidate.importance,
            confidence=candidate.confidence,
            source_type=st_enum.value,
            source_id=source_id,
            source_text=source_text,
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
                },
            )
        except Exception as e:
            logger.error(f"Failed to generate embedding for memory {mem_db.id}: {e}")

        return mem_db

    async def get_memory(self, memory_id: str, user_id: str = "default_user") -> Optional[MemoryDB]:
        """Fetch single memory by ID enforcing user isolation."""
        return await self.repo.get_by_id(memory_id, user_id)

    async def update_memory(
        self,
        memory_id: str,
        user_id: str = "default_user",
        **fields: Any,
    ) -> Optional[MemoryDB]:
        """Update memory fields and recompute embedding if content changed."""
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
                    },
                )
            except Exception as e:
                logger.error(f"Failed to update embedding for memory {mem_db.id}: {e}")

        return mem_db

    async def delete_memory(self, memory_id: str, user_id: str = "default_user") -> bool:
        """Soft-delete memory and remove from vector store index."""
        deleted = await self.repo.soft_delete(memory_id, user_id)
        if deleted:
            try:
                await self.vector_store.delete([memory_id])
            except Exception as e:
                logger.warning(f"Failed to remove vector on memory delete: {e}")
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
        return await self.retriever.retrieve(
            query=query,
            user_id=user_id,
            project_id=project_id,
            top_k=top_k,
        )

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

        lines = []
        for idx, sm in enumerate(scored, start=1):
            m = sm.memory
            lines.append(f"[{idx}] ({m.memory_type.value.upper()}) {m.content}")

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
        if not settings.enabled:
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
            )
            if created:
                stored_ids.append(created.id)

        return stored_ids
