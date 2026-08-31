"""Web and Search Caching Subsystem with TTL expiration."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import time
from typing import Any, Dict, Optional


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class WebCacheEntry:
    """Cached webpage or search payload."""
    key: str
    data: Any
    retrieved_at: datetime = field(default_factory=utc_now)
    expires_at_timestamp: float = 0.0

    def is_expired(self) -> bool:
        return time.time() > self.expires_at_timestamp


class WebCache:
    """In-memory TTL cache for retrieved webpage content."""

    def __init__(self, ttl_seconds: float = 300.0):
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, WebCacheEntry] = {}

    def _normalize_key(self, url: str) -> str:
        return url.strip().rstrip("/").lower()

    def get(self, url: str) -> Optional[WebCacheEntry]:
        key = self._normalize_key(url)
        entry = self._cache.get(key)
        if not entry:
            return None

        if entry.is_expired():
            del self._cache[key]
            return None

        return entry

    def set(self, url: str, data: Any) -> None:
        key = self._normalize_key(url)
        expires_at = time.time() + self.ttl_seconds
        self._cache[key] = WebCacheEntry(
            key=key,
            data=data,
            expires_at_timestamp=expires_at,
        )

    def clear(self) -> None:
        self._cache.clear()

    def size(self) -> int:
        return len(self._cache)


class SearchCache:
    """In-memory cache for search queries."""

    def __init__(self, ttl_seconds: float = 300.0):
        self.ttl_seconds = ttl_seconds
        self._cache: Dict[str, WebCacheEntry] = {}

    def _hash_query(self, query: str, provider: str = "default") -> str:
        normalized = f"{provider.lower()}:{query.strip().lower()}"
        return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    def get(self, query: str, provider: str = "default") -> Optional[Any]:
        key = self._hash_query(query, provider)
        entry = self._cache.get(key)
        if not entry:
            return None

        if entry.is_expired():
            del self._cache[key]
            return None

        return entry.data

    def set(self, query: str, data: Any, provider: str = "default") -> None:
        key = self._hash_query(query, provider)
        expires_at = time.time() + self.ttl_seconds
        self._cache[key] = WebCacheEntry(
            key=key,
            data=data,
            expires_at_timestamp=expires_at,
        )
