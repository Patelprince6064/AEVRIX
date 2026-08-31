"""Base Document Processor Abstraction and Structured Extraction Container."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
import re
from typing import Any, Dict, List, Optional


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class ExtractedDocument:
    """Normalized structured representation of extracted document content."""
    filename: str
    file_type: str
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    character_count: int = 0
    page_count: Optional[int] = None
    row_count: Optional[int] = None
    column_names: Optional[List[str]] = None
    chunks: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=utc_now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "filename": self.filename,
            "file_type": self.file_type,
            "character_count": self.character_count,
            "page_count": self.page_count,
            "row_count": self.row_count,
            "column_names": self.column_names,
            "metadata": self.metadata,
            "content_preview": self.content[:1000] + ("..." if len(self.content) > 1000 else ""),
        }

    def chunk_content(self, chunk_size: int = 3000, overlap: int = 200) -> List[str]:
        """Split document text into clean search chunks."""
        if not self.content:
            return []
        chunks = []
        start = 0
        text_len = len(self.content)
        effective_overlap = min(overlap, max(0, chunk_size // 2))
        step = max(1, chunk_size - effective_overlap)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            chunks.append(self.content[start:end])
            if end >= text_len:
                break
            start += step
        self.chunks = chunks
        return chunks

    def search_chunks(self, query: str, max_results: int = 5) -> List[Dict[str, Any]]:
        """Search text chunks for keyword or term matches."""
        if not self.chunks:
            self.chunk_content()

        q_terms = [t.lower() for t in query.split() if len(t) > 2]
        if not q_terms:
            q_terms = [query.lower().strip()]

        scored_chunks = []
        for i, chunk in enumerate(self.chunks, 1):
            chunk_lower = chunk.lower()
            score = sum(chunk_lower.count(term) for term in q_terms)
            if score > 0:
                scored_chunks.append({
                    "chunk_index": i,
                    "score": score,
                    "snippet": chunk.strip()[:600],
                })

        scored_chunks.sort(key=lambda x: x["score"], reverse=True)
        return scored_chunks[:max_results]


class DocumentProcessor(ABC):
    """Abstract Base Class for all document extractors."""

    supported_extensions: List[str] = []

    @abstractmethod
    def supports(self, file_type: str) -> bool:
        """Check if this processor handles the given file type."""
        raise NotImplementedError

    @abstractmethod
    def extract(self, file_path: str, max_chars: int = 30000) -> ExtractedDocument:
        """Extract structured content and metadata from the document on disk."""
        raise NotImplementedError
