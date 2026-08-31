"""Source Tracking and Citation Management for AEVRIX Agent."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
import uuid


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class SourceReference:
    """Represents a verified web source retrieved during research."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    url: str = ""
    title: str = ""
    domain: str = ""
    source_type: str = "webpage"  # 'search_result', 'webpage', 'browser_page'
    retrieved_at: datetime = field(default_factory=utc_now)
    metadata: Dict[str, Any] = field(default_factory=dict)
    index: int = 1

    @classmethod
    def from_url(
        cls,
        url: str,
        title: str = "",
        source_type: str = "webpage",
        metadata: Optional[Dict[str, Any]] = None,
        index: int = 1,
    ) -> "SourceReference":
        parsed = urlparse(url)
        domain = parsed.netloc or "web"
        return cls(
            url=url,
            title=title.strip() or domain,
            domain=domain,
            source_type=source_type,
            retrieved_at=utc_now(),
            metadata=metadata or {},
            index=index,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "url": self.url,
            "title": self.title,
            "domain": self.domain,
            "source_type": self.source_type,
            "retrieved_at": self.retrieved_at.isoformat() if self.retrieved_at else None,
            "metadata": self.metadata,
            "index": self.index,
        }


class CitationManager:
    """Manages source registrations, deduplication, and generates verified markdown citations."""

    def __init__(self):
        self._sources: Dict[str, SourceReference] = {}  # keyed by normalized URL
        self._ordered_sources: List[SourceReference] = []

    def add_source(
        self,
        url: str,
        title: str = "",
        source_type: str = "webpage",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> SourceReference:
        """Register or retrieve an existing source reference by URL."""
        norm_url = url.strip().rstrip("/")
        if norm_url in self._sources:
            existing = self._sources[norm_url]
            if title and (not existing.title or existing.title == existing.domain):
                existing.title = title
            return existing

        next_index = len(self._ordered_sources) + 1
        source = SourceReference.from_url(
            url=url,
            title=title,
            source_type=source_type,
            metadata=metadata,
            index=next_index,
        )
        self._sources[norm_url] = source
        self._ordered_sources.append(source)
        return source

    def add_sources_from_search(self, results: List[Dict[str, Any]]) -> List[SourceReference]:
        """Bulk register sources from a search result list."""
        added = []
        for r in results:
            url = r.get("url")
            if url:
                src = self.add_source(
                    url=url,
                    title=r.get("title", ""),
                    source_type="search_result",
                    metadata={"snippet": r.get("snippet", "")},
                )
                added.append(src)
        return added

    def get_source_by_index(self, index: int) -> Optional[SourceReference]:
        for src in self._ordered_sources:
            if src.index == index:
                return src
        return None

    def list_sources(self) -> List[SourceReference]:
        return list(self._ordered_sources)

    def format_sources_section(self) -> str:
        """Generate markdown footer with numbered citations."""
        if not self._ordered_sources:
            return ""

        lines = ["\n\n### Sources"]
        for src in self._ordered_sources:
            lines.append(f"[{src.index}] [{src.title}]({src.url}) — *{src.domain}*")

        return "\n".join(lines)

    def verify_citations_in_text(self, text: str) -> List[int]:
        """Find all citation indexes referenced in text e.g. [1], [2]."""
        matches = re.findall(r"\[(\d+)\]", text)
        return [int(m) for m in matches if int(m) <= len(self._ordered_sources)]
