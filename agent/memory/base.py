"""Abstract base classes and contracts for the AEVRIX Memory System."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from agent.memory.entry import MemoryEntry
from agent.memory.types import MemoryStatus, MemoryType


@dataclass
class VectorSearchResult:
    """Result returned by a VectorStore similarity query."""
    id: str
    score: float  # Cosine similarity score in range [0.0, 1.0]
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ScoredMemory:
    """Memory entry annotated with retrieval and ranking scores."""
    memory: MemoryEntry
    semantic_score: float = 0.0
    keyword_score: float = 0.0
    hybrid_score: float = 0.0
    recency_score: float = 0.0
    scope_match: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        data = self.memory.to_dict()
        data["scores"] = {
            "semantic_score": self.semantic_score,
            "keyword_score": self.keyword_score,
            "hybrid_score": self.hybrid_score,
            "recency_score": self.recency_score,
            "scope_match": self.scope_match,
        }
        return data


class MemoryStore(ABC):
    """Abstract interface for storing, updating, and querying memory entries."""

    @abstractmethod
    async def add(self, entry: MemoryEntry) -> str:
        """Store a new memory entry and return its ID."""
        pass

    @abstractmethod
    async def get(self, memory_id: str, user_id: str) -> Optional[MemoryEntry]:
        """Fetch a specific memory entry by ID and user ID."""
        pass

    @abstractmethod
    async def update(self, memory_id: str, user_id: str, **updates: Any) -> Optional[MemoryEntry]:
        """Update fields of an existing memory entry."""
        pass

    @abstractmethod
    async def delete(self, memory_id: str, user_id: str) -> bool:
        """Soft-delete a memory entry (set status to deleted)."""
        pass

    @abstractmethod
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
        """List memory entries matching scope and status filters."""
        pass

    @abstractmethod
    async def search_keyword(
        self,
        query: str,
        user_id: str,
        project_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[MemoryEntry]:
        """Search memory entries by keyword text matching."""
        pass

    @abstractmethod
    async def archive_conflicting(
        self,
        user_id: str,
        content_topic: str,
        memory_type: MemoryType,
    ) -> int:
        """Archive older active memories that directly conflict with new statements."""
        pass


class EmbeddingProvider(ABC):
    """Abstract interface for text embedding models."""

    @abstractmethod
    async def embed(self, texts: List[str]) -> List[List[float]]:
        """Compute vector embeddings for a list of text strings."""
        pass

    async def embed_one(self, text: str) -> List[float]:
        """Compute vector embedding for a single text string."""
        results = await self.embed([text])
        return results[0] if results else []

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Return the vector dimensionality (e.g. 384)."""
        pass

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the identifier of the embedding model."""
        pass


class VectorStore(ABC):
    """Abstract interface for dense vector persistence and cosine similarity search."""

    @abstractmethod
    async def upsert(self, id: str, vector: List[float], metadata: Dict[str, Any]) -> None:
        """Insert or update a vector embedding with associated metadata."""
        pass

    @abstractmethod
    async def search(
        self,
        query_vector: List[float],
        limit: int = 10,
        filter_metadata: Optional[Dict[str, Any]] = None,
    ) -> List[VectorSearchResult]:
        """Query nearest vector neighbors ranked by cosine similarity."""
        pass

    @abstractmethod
    async def delete(self, ids: List[str]) -> None:
        """Delete specific vectors by their IDs."""
        pass

    @abstractmethod
    async def delete_by_filter(self, filter_metadata: Dict[str, Any]) -> int:
        """Delete all vectors matching specified metadata filters."""
        pass
