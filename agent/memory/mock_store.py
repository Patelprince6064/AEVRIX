"""Mock in-memory stores and embedding providers for unit testing."""
import hashlib
import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from agent.memory.base import (
    EmbeddingProvider,
    MemoryStore,
    VectorSearchResult,
    VectorStore,
)
from agent.memory.entry import MemoryEntry
from agent.memory.types import MemoryStatus, MemoryType


class MockEmbeddingProvider(EmbeddingProvider):
    """Generates deterministic pseudo-random unit vectors based on text SHA256 hashes."""

    def __init__(self, dimensions: int = 384):
        self._dimensions = dimensions

    @property
    def dimensions(self) -> int:
        return self._dimensions

    @property
    def model_name(self) -> str:
        return "mock-embedding-v1"

    async def embed(self, texts: List[str]) -> List[List[float]]:
        embeddings = []
        for text in texts:
            # Deterministic vector from text hash
            h = hashlib.sha256(text.encode("utf-8")).digest()
            raw_vec = []
            for i in range(self._dimensions):
                byte_val = h[i % len(h)]
                # Map byte 0-255 to -1.0 to 1.0
                raw_vec.append((byte_val / 127.5) - 1.0)

            # Normalize to unit vector
            norm = math.sqrt(sum(x * x for x in raw_vec)) or 1.0
            unit_vec = [x / norm for x in raw_vec]
            embeddings.append(unit_vec)
        return embeddings


class MockVectorStore(VectorStore):
    """In-memory vector store using cosine similarity for testing."""

    def __init__(self):
        self._vectors: Dict[str, List[float]] = {}
        self._metadata: Dict[str, Dict[str, Any]] = {}

    async def upsert(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        self._vectors[id] = vector
        self._metadata[id] = metadata

    async def search(
        self,
        query_vector: List[float],
        limit: int = 10,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[VectorSearchResult]:
        if not self._vectors:
            return []

        results = []
        q_norm = math.sqrt(sum(x * x for x in query_vector)) or 1.0

        for vec_id, vec in self._vectors.items():
            meta = self._metadata.get(vec_id, {})
            # Apply metadata filters if provided
            if filter_metadata:
                match = True
                for k, v in filter_metadata.items():
                    if meta.get(k) != v:
                        match = False
                        break
                if not match:
                    continue

            # Compute Cosine Similarity
            dot_product = sum(q * v for q, v in zip(query_vector, vec))
            v_norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            cosine_sim = max(0.0, min(1.0, (dot_product / (q_norm * v_norm) + 1.0) / 2.0))

            results.append(VectorSearchResult(id=vec_id, score=round(cosine_sim, 4), metadata=meta))

        # Sort descending by score
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:limit]

    async def delete(self, ids: List[str]) -> None:
        for vid in ids:
            self._vectors.pop(vid, None)
            self._metadata.pop(vid, None)

    async def delete_by_filter(self, filter_metadata: Dict[str, Any]) -> int:
        to_delete = []
        for vid, meta in self._metadata.items():
            match = True
            for k, v in filter_metadata.items():
                if meta.get(k) != v:
                    match = False
                    break
            if match:
                to_delete.append(vid)

        await self.delete(to_delete)
        return len(to_delete)


class MockMemoryStore(MemoryStore):
    """In-memory implementation of MemoryStore for unit tests and offline testing."""

    def __init__(self):
        self._memories: Dict[str, MemoryEntry] = {}

    async def add(self, entry: MemoryEntry) -> str:
        self._memories[entry.id] = entry
        return entry.id

    async def get(self, memory_id: str, user_id: str) -> Optional[MemoryEntry]:
        mem = self._memories.get(memory_id)
        if mem and mem.user_id == user_id:
            return mem
        return None

    async def update(self, memory_id: str, user_id: str, **updates: Any) -> Optional[MemoryEntry]:
        mem = await self.get(memory_id, user_id)
        if not mem:
            return None

        for k, v in updates.items():
            if hasattr(mem, k):
                setattr(mem, k, v)
        mem.updated_at = datetime.now(tz=timezone.utc)
        return mem

    async def delete(self, memory_id: str, user_id: str) -> bool:
        mem = await self.get(memory_id, user_id)
        if not mem:
            return False
        mem.status = MemoryStatus.DELETED
        mem.updated_at = datetime.now(tz=timezone.utc)
        return True

    async def list(
        self,
        user_id: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        memory_type: Optional[MemoryType] = None,
        status: Optional[MemoryStatus] = MemoryStatus.ACTIVE,
        limit: int = 50,
        offset: int = 0,
    ) -> List[MemoryEntry]:
        results = []
        for mem in self._memories.values():
            if mem.user_id != user_id:
                continue
            if status is not None and mem.status != status:
                continue
            if project_id is not None and mem.project_id != project_id:
                continue
            if conversation_id is not None and mem.conversation_id != conversation_id:
                continue
            if memory_type is not None and mem.memory_type != memory_type:
                continue
            results.append(mem)

        # Sort by updated_at descending
        results.sort(key=lambda m: m.updated_at, reverse=True)
        return results[offset : offset + limit]

    async def search_keyword(
        self,
        query: str,
        user_id: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[MemoryEntry]:
        query_lower = query.lower()
        results = []
        for mem in self._memories.values():
            if mem.user_id != user_id or mem.status != MemoryStatus.ACTIVE:
                continue
            if project_id is not None and mem.project_id != project_id:
                continue
            if conversation_id is not None and mem.conversation_id != conversation_id:
                continue

            if query_lower in mem.content.lower() or (mem.summary and query_lower in mem.summary.lower()):
                results.append(mem)

        return results[:limit]

    async def archive_conflicting(
        self,
        user_id: str,
        content_topic: str,
        memory_type: MemoryType,
    ) -> int:
        archived_count = 0
        topic_lower = content_topic.lower()
        for mem in self._memories.values():
            if (
                mem.user_id == user_id
                and mem.status == MemoryStatus.ACTIVE
                and mem.memory_type == memory_type
                and topic_lower in mem.content.lower()
            ):
                mem.status = MemoryStatus.ARCHIVED
                mem.updated_at = datetime.now(tz=timezone.utc)
                archived_count += 1
        return archived_count
