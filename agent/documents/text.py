"""Plain Text and Source Code Document Processor."""
import os
from typing import List

from agent.documents.base import DocumentProcessor, ExtractedDocument


class TextDocumentProcessor(DocumentProcessor):
    """Processes plain text files (.txt, .log, .py, etc.)."""

    supported_extensions: List[str] = ["txt", "log", "text"]

    def supports(self, file_type: str) -> bool:
        return file_type.lower().strip() in self.supported_extensions

    def extract(self, file_path: str, max_chars: int = 30000) -> ExtractedDocument:
        filename = os.path.basename(file_path)
        if not os.path.exists(file_path):
            return ExtractedDocument(filename=filename, file_type="txt", content="", character_count=0)

        encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
        raw_text = ""
        for enc in encodings:
            try:
                with open(file_path, "r", encoding=enc, errors="replace") as f:
                    raw_text = f.read(max_chars * 2)
                break
            except Exception:
                continue

        line_count = len(raw_text.splitlines())
        word_count = len(raw_text.split())
        truncated_text = raw_text[:max_chars]

        doc = ExtractedDocument(
            filename=filename,
            file_type="txt",
            content=truncated_text,
            character_count=len(truncated_text),
            metadata={"lines": line_count, "line_count": line_count, "words": word_count, "word_count": word_count},
        )
        doc.chunk_content()
        return doc
