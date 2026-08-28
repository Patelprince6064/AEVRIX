"""Document intelligence: understanding, chunking, and metadata extraction."""
import hashlib
import logging
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nova.intelligence.document_intelligence")


class ChunkStrategy(str, Enum):
    HEADING = "heading"
    SECTION = "section"
    PARAGRAPH = "paragraph"
    SEMANTIC = "semantic"
    FIXED_SIZE = "fixed_size"
    CODE_AWARE = "code_aware"


@dataclass
class DocumentMetadata:
    title: str = ""
    author: str = ""
    created_at: str = ""
    updated_at: str = ""
    file_type: str = ""
    language: str = "en"
    page_count: int = 0
    word_count: int = 0
    char_count: int = 0
    sections: List[str] = field(default_factory=list)
    headings: List[str] = field(default_factory=list)
    tables: int = 0
    code_blocks: int = 0
    entities: List[Dict[str, str]] = field(default_factory=list)
    custom: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DocumentChunk:
    chunk_id: str
    document_id: str
    content: str
    chunk_index: int
    section: str = ""
    heading: str = ""
    content_hash: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding_reference: str = ""

    def __post_init__(self):
        if not self.content_hash:
            self.content_hash = hashlib.sha256(self.content.encode()).hexdigest()[:16]


@dataclass
class DocumentIntelligenceResult:
    document_id: str
    metadata: DocumentMetadata
    chunks: List[DocumentChunk]
    total_chunks: int
    strategy_used: ChunkStrategy


class DocumentIntelligenceEngine:
    """Advanced document understanding and intelligent chunking."""

    def __init__(
        self,
        default_strategy: ChunkStrategy = ChunkStrategy.HEADING,
        chunk_size: int = 800,
        chunk_overlap: int = 100,
        max_chunks: int = 50,
    ):
        self.default_strategy = default_strategy
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.max_chunks = max_chunks

    def extract_metadata(
        self,
        content: str,
        filename: str = "",
        file_type: str = "",
    ) -> DocumentMetadata:
        words = content.split()
        headings = []
        sections = []
        code_blocks = len(re.findall(r'```', content)) // 2
        tables = content.count("|---") + content.count("| ---")

        for line in content.split("\n"):
            stripped = line.strip()
            if stripped.startswith("#"):
                level = len(stripped) - len(stripped.lstrip("#"))
                heading_text = stripped.lstrip("# ").strip()
                headings.append(heading_text)
                if level <= 2:
                    sections.append(heading_text)

        entities = self._extract_entities(content)

        return DocumentMetadata(
            title=filename or (headings[0] if headings else "Untitled"),
            file_type=file_type,
            word_count=len(words),
            char_count=len(content),
            headings=headings,
            sections=sections,
            code_blocks=code_blocks,
            tables=tables,
            entities=entities,
        )

    def _extract_entities(self, content: str) -> List[Dict[str, str]]:
        entities = []
        tech_pattern = re.compile(
            r'\b(python|javascript|typescript|react|fastapi|django|postgresql|mongodb|redis|docker|kubernetes|aws|git)\b',
            re.IGNORECASE,
        )
        for m in tech_pattern.finditer(content):
            entities.append({"type": "technology", "value": m.group(0).lower()})

        url_pattern = re.compile(r'https?://[^\s<>"]+')
        for m in url_pattern.finditer(content):
            entities.append({"type": "url", "value": m.group(0)})

        file_pattern = re.compile(r'`([a-zA-Z0-9_\-/]+\.[a-zA-Z]{1,10})`')
        for m in file_pattern.finditer(content):
            entities.append({"type": "file", "value": m.group(1)})

        return entities

    def chunk_document(
        self,
        content: str,
        document_id: str,
        strategy: Optional[ChunkStrategy] = None,
        metadata: Optional[DocumentMetadata] = None,
    ) -> DocumentIntelligenceResult:
        strat = strategy or self.default_strategy

        if strat == ChunkStrategy.HEADING:
            chunks = self._chunk_by_heading(content, document_id)
        elif strat == ChunkStrategy.CODE_AWARE:
            chunks = self._chunk_code_aware(content, document_id)
        elif strat == ChunkStrategy.SEMANTIC:
            chunks = self._chunk_by_paragraph(content, document_id)
        elif strat == ChunkStrategy.PARAGRAPH:
            chunks = self._chunk_by_paragraph(content, document_id)
        else:
            chunks = self._chunk_fixed_size(content, document_id)

        if not chunks:
            chunks = self._chunk_fixed_size(content, document_id)

        chunks = chunks[:self.max_chunks]

        for i, chunk in enumerate(chunks):
            chunk.chunk_index = i

        if metadata is None:
            metadata = self.extract_metadata(content)

        return DocumentIntelligenceResult(
            document_id=document_id,
            metadata=metadata,
            chunks=chunks,
            total_chunks=len(chunks),
            strategy_used=strat,
        )

    def _chunk_by_heading(self, content: str, document_id: str) -> List[DocumentChunk]:
        chunks = []
        sections = re.split(r'\n(?=#{1,3}\s)', content)
        current_heading = ""

        for section in sections:
            heading_match = re.match(r'^(#{1,3})\s+(.+)', section)
            if heading_match:
                current_heading = heading_match.group(2).strip()
                section = section[heading_match.end():].strip()

            if not section.strip():
                continue

            if len(section) > self.chunk_size * 2:
                sub_chunks = self._split_text(section, self.chunk_size, self.chunk_overlap)
                for sub in sub_chunks:
                    chunks.append(DocumentChunk(
                        chunk_id=f"{document_id}_c{len(chunks)}",
                        document_id=document_id,
                        content=sub,
                        chunk_index=len(chunks),
                        heading=current_heading,
                    ))
            else:
                chunks.append(DocumentChunk(
                    chunk_id=f"{document_id}_c{len(chunks)}",
                    document_id=document_id,
                    content=section.strip(),
                    chunk_index=len(chunks),
                    heading=current_heading,
                ))

        return chunks

    def _chunk_code_aware(self, content: str, document_id: str) -> List[DocumentChunk]:
        chunks = []
        parts = re.split(r'(```[\s\S]*?```)', content)

        for part in parts:
            if part.startswith("```"):
                if len(part) > self.chunk_size:
                    sub_chunks = self._split_text(part, self.chunk_size, self.chunk_overlap)
                    for sub in sub_chunks:
                        chunks.append(DocumentChunk(
                            chunk_id=f"{document_id}_c{len(chunks)}",
                            document_id=document_id,
                            content=sub,
                            chunk_index=len(chunks),
                            section="code",
                        ))
                else:
                    chunks.append(DocumentChunk(
                        chunk_id=f"{document_id}_c{len(chunks)}",
                        document_id=document_id,
                        content=part.strip(),
                        chunk_index=len(chunks),
                        section="code",
                    ))
            else:
                if len(part) > self.chunk_size:
                    sub_chunks = self._split_text(part, self.chunk_size, self.chunk_overlap)
                    for sub in sub_chunks:
                        chunks.append(DocumentChunk(
                            chunk_id=f"{document_id}_c{len(chunks)}",
                            document_id=document_id,
                            content=sub,
                            chunk_index=len(chunks),
                            section="text",
                        ))
                elif part.strip():
                    chunks.append(DocumentChunk(
                        chunk_id=f"{document_id}_c{len(chunks)}",
                        document_id=document_id,
                        content=part.strip(),
                        chunk_index=len(chunks),
                        section="text",
                    ))

        return chunks

    def _chunk_by_paragraph(self, content: str, document_id: str) -> List[DocumentChunk]:
        paragraphs = re.split(r'\n\s*\n', content)
        chunks = []

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
            if len(para) > self.chunk_size * 2:
                sub_chunks = self._split_text(para, self.chunk_size, self.chunk_overlap)
                for sub in sub_chunks:
                    chunks.append(DocumentChunk(
                        chunk_id=f"{document_id}_c{len(chunks)}",
                        document_id=document_id,
                        content=sub,
                        chunk_index=len(chunks),
                        section="paragraph",
                    ))
            else:
                chunks.append(DocumentChunk(
                    chunk_id=f"{document_id}_c{len(chunks)}",
                    document_id=document_id,
                    content=para,
                    chunk_index=len(chunks),
                    section="paragraph",
                ))

        return chunks

    def _chunk_fixed_size(self, content: str, document_id: str) -> List[DocumentChunk]:
        chunks = []
        split_parts = self._split_text(content, self.chunk_size, self.chunk_overlap)

        for part in split_parts:
            chunks.append(DocumentChunk(
                chunk_id=f"{document_id}_c{len(chunks)}",
                document_id=document_id,
                content=part,
                chunk_index=len(chunks),
                section="fixed",
            ))

        return chunks

    def _split_text(self, text: str, chunk_size: int, overlap: int) -> List[str]:
        if len(text) <= chunk_size:
            return [text]

        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]

            if end < len(text):
                last_period = chunk.rfind(".")
                last_newline = chunk.rfind("\n")
                split_at = max(last_period, last_newline)
                if split_at > chunk_size * 0.5:
                    end = start + split_at + 1
                    chunk = text[start:end]

            chunks.append(chunk.strip())
            start = end - overlap
            if start >= len(text):
                break

        return chunks

    def extract_code_symbols(self, content: str) -> List[Dict[str, str]]:
        symbols = []
        class_pattern = re.compile(r'class\s+(\w+)')
        for m in class_pattern.finditer(content):
            symbols.append({"type": "class", "name": m.group(1)})

        func_pattern = re.compile(r'(?:def|function)\s+(\w+)')
        for m in func_pattern.finditer(content):
            symbols.append({"type": "function", "name": m.group(1)})

        import_pattern = re.compile(r'(?:import|from)\s+([\w.]+)')
        for m in import_pattern.finditer(content):
            symbols.append({"type": "import", "name": m.group(1)})

        route_pattern = re.compile(r'@(?:app|router)\.(get|post|put|delete|patch)\(["\']([^"\']+)')
        for m in route_pattern.finditer(content):
            symbols.append({"type": "route", "name": f"{m.group(1).upper()} {m.group(2)}"})

        return symbols
