"""Markdown Document Processor."""
import os
import re
from typing import List

from agent.documents.base import DocumentProcessor, ExtractedDocument


class MarkdownDocumentProcessor(DocumentProcessor):
    """Processes Markdown documents, extracting sections, headings, and code blocks."""

    supported_extensions: List[str] = ["md", "markdown"]

    def supports(self, file_type: str) -> bool:
        return file_type.lower().strip() in self.supported_extensions

    def extract(self, file_path: str, max_chars: int = 30000) -> ExtractedDocument:
        filename = os.path.basename(file_path)
        if not os.path.exists(file_path):
            return ExtractedDocument(filename=filename, file_type="md", content="", character_count=0)

        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw_text = f.read(max_chars * 2)

        headings = re.findall(r"^#{1,6}\s+(.+)$", raw_text, re.MULTILINE)
        code_blocks = len(re.findall(r"```", raw_text)) // 2
        words = len(raw_text.split())
        truncated_text = raw_text[:max_chars]

        meta = {
            "heading_count": len(headings),
            "headings_sample": headings[:10],
            "code_blocks_count": code_blocks,
            "code_blocks": code_blocks,
            "word_count": words,
            "words": words,
        }

        doc = ExtractedDocument(
            filename=filename,
            file_type="md",
            content=truncated_text,
            character_count=len(truncated_text),
            metadata=meta,
        )
        doc.chunk_content()
        return doc
