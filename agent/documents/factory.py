"""Document Processor Factory and Registry."""
import os
from typing import Dict, Optional

from agent.documents.base import DocumentProcessor, ExtractedDocument
from agent.documents.csv_doc import CSVDocumentProcessor
from agent.documents.docx import DOCXDocumentProcessor
from agent.documents.json_doc import JSONDocumentProcessor
from agent.documents.markdown import MarkdownDocumentProcessor
from agent.documents.pdf import PDFDocumentProcessor
from agent.documents.text import TextDocumentProcessor
from agent.documents.xlsx import XLSXDocumentProcessor


class DocumentProcessorFactory:
    """Factory to dispatch file paths to their respective DocumentProcessor."""

    _processors = [
        CSVDocumentProcessor(),
        JSONDocumentProcessor(),
        PDFDocumentProcessor(),
        DOCXDocumentProcessor(),
        XLSXDocumentProcessor(),
        MarkdownDocumentProcessor(),
        TextDocumentProcessor(),  # Fallback processor
    ]

    @classmethod
    def get_processor_for_file(cls, file_path_or_type: str) -> DocumentProcessor:
        """Find matching processor for file path or extension."""
        ext = file_path_or_type.lower().split(".")[-1].lstrip(".")
        for proc in cls._processors:
            if proc.supports(ext):
                return proc
        return TextDocumentProcessor()

    @classmethod
    def extract_document(cls, file_path: str, max_chars: int = 30000) -> ExtractedDocument:
        """Extract structured document content using the appropriate processor."""
        processor = cls.get_processor_for_file(file_path)
        return processor.extract(file_path, max_chars=max_chars)
