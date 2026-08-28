"""Retrieval caching and semantic cache."""
import hashlib
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nova.intelligence.cache")


@dataclass
class CacheEntry:
    key: str
    value: Any
    created_at: float
    ttl_seconds: float
    user_id: str = ""
    project_id: str = ""
    access_count: int = 0
    last_accessed: float = 0.0

    def is_expired(self) -> bool:
        return time.time() - self.created_at > self.ttl_seconds

    def touch(self) -> None:
        self.access_count += 1
        self.last_accessed = time.time()


class RetrievalCache:
    """Caches retrieval results for repeated queries."""

    def __init__(
        self,
        default_ttl: float = 300.0,
        max_entries: int = 1000,
        semantic_threshold: float = 0.95,
    ):
        self.default_ttl = default_ttl
        self.max_entries = max_entries
        self.semantic_threshold = semantic_threshold
        self._cache: Dict[str, CacheEntry] = {}

    def _make_key(
        self,
        query: str,
        user_id: str,
        project_id: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> str:
        key_parts = [query.lower().strip(), user_id]
        if project_id:
            key_parts.append(project_id)
        if filters:
            for k in sorted(filters.keys()):
                key_parts.append(f"{k}={filters[k]}")
        raw = "|".join(key_parts)
        return hashlib.sha256(raw.encode()).hexdigest()[:32]

    def get(
        self,
        query: str,
        user_id: str,
        project_id: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Optional[Any]:
        key = self._make_key(query, user_id, project_id, filters)
        entry = self._cache.get(key)

        if entry is None:
            return None

        if entry.is_expired():
            del self._cache[key]
            return None

        if entry.user_id != user_id:
            return None

        entry.touch()
        logger.debug(f"Cache hit for query: {query[:50]}...")
        return entry.value

    def set(
        self,
        query: str,
        value: Any,
        user_id: str,
        project_id: Optional[str] = None,
        filters: Optional[Dict[str, Any]] = None,
        ttl: Optional[float] = None,
    ) -> None:
        if len(self._cache) >= self.max_entries:
            self._evict()

        key = self._make_key(query, user_id, project_id, filters)
        self._cache[key] = CacheEntry(
            key=key,
            value=value,
            created_at=time.time(),
            ttl_seconds=ttl or self.default_ttl,
            user_id=user_id,
            project_id=project_id or "",
            last_accessed=time.time(),
        )
        logger.debug(f"Cached result for query: {query[:50]}...")

    def invalidate(
        self,
        query: Optional[str] = None,
        user_id: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> int:
        keys_to_remove = []
        for key, entry in self._cache.items():
            if user_id and entry.user_id != user_id:
                continue
            if project_id and entry.project_id != project_id:
                continue
            if query and query.lower().strip() not in entry.key:
                continue
            keys_to_remove.append(key)

        for key in keys_to_remove:
            del self._cache[key]

        return len(keys_to_remove)

    def clear(self, user_id: Optional[str] = None) -> int:
        if user_id:
            keys = [k for k, v in self._cache.items() if v.user_id == user_id]
            for k in keys:
                del self._cache[k]
            return len(keys)
        else:
            count = len(self._cache)
            self._cache.clear()
            return count

    def _evict(self) -> None:
        if not self._cache:
            return

        sorted_entries = sorted(
            self._cache.items(),
            key=lambda x: (x[1].last_accessed, x[1].access_count),
        )

        evict_count = max(1, len(self._cache) // 4)
        for key, _ in sorted_entries[:evict_count]:
            del self._cache[key]

        logger.debug(f"Evicted {evict_count} cache entries")

    def stats(self) -> Dict[str, Any]:
        total = len(self._cache)
        expired = sum(1 for e in self._cache.values() if e.is_expired())
        total_access = sum(e.access_count for e in self._cache.values())
        return {
            "total_entries": total,
            "expired_entries": expired,
            "total_access_count": total_access,
            "max_entries": self.max_entries,
        }


class SemanticCache:
    """Cache that matches semantically equivalent queries."""

    def __init__(
        self,
        embedding_provider=None,
        similarity_threshold: float = 0.92,
        default_ttl: float = 300.0,
        max_entries: int = 500,
    ):
        self.embedding_provider = embedding_provider
        self.similarity_threshold = similarity_threshold
        self.default_ttl = default_ttl
        self.max_entries = max_entries
        self._cache: List[Dict[str, Any]] = []

    async def get(
        self,
        query: str,
        user_id: str,
        project_id: Optional[str] = None,
    ) -> Optional[Any]:
        if not self.embedding_provider:
            return None

        self._clean_expired()

        query_vec = await self.embedding_provider.embed_one(query)

        best_match = None
        best_score = 0.0

        for entry in self._cache:
            if entry["user_id"] != user_id:
                continue
            if project_id and entry.get("project_id") != project_id:
                continue

            score = self._cosine_similarity(query_vec, entry["embedding"])
            if score > best_score and score >= self.similarity_threshold:
                best_score = score
                best_match = entry

        if best_match:
            best_match["access_count"] = best_match.get("access_count", 0) + 1
            logger.debug(f"Semantic cache hit (similarity={best_score:.3f})")
            return best_match["value"]

        return None

    async def set(
        self,
        query: str,
        value: Any,
        user_id: str,
        project_id: Optional[str] = None,
        ttl: Optional[float] = None,
    ) -> None:
        if not self.embedding_provider:
            return

        if len(self._cache) >= self.max_entries:
            self._cache.sort(key=lambda x: x.get("access_count", 0))
            self._cache = self._cache[len(self._cache) // 4:]

        query_vec = await self.embedding_provider.embed_one(query)

        self._cache.append({
            "query": query,
            "embedding": query_vec,
            "value": value,
            "user_id": user_id,
            "project_id": project_id or "",
            "created_at": time.time(),
            "ttl": ttl or self.default_ttl,
            "access_count": 0,
        })

    def _clean_expired(self) -> None:
        now = time.time()
        self._cache = [e for e in self._cache if now - e["created_at"] < e.get("ttl", self.default_ttl)]

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        if len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x * x for x in a) ** 0.5
        norm_b = sum(x * x for x in b) ** 0.5
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    def clear(self, user_id: Optional[str] = None) -> int:
        if user_id:
            before = len(self._cache)
            self._cache = [e for e in self._cache if e["user_id"] != user_id]
            return before - len(self._cache)
        else:
            count = len(self._cache)
            self._cache.clear()
            return count
