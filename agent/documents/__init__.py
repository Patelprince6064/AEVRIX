"""Document Processing Package for AEVRIX Agent."""
from agent.documents.base import DocumentProcessor, ExtractedDocument
from agent.documents.csv_doc import CSVDocumentProcessor
from agent.documents.docx import DOCXDocumentProcessor
from agent.documents.factory import DocumentProcessorFactory
from agent.documents.json_doc import JSONDocumentProcessor
from agent.documents.markdown import MarkdownDocumentProcessor
from agent.documents.pdf import PDFDocumentProcessor
from agent.documents.text import TextDocumentProcessor
from agent.documents.xlsx import XLSXDocumentProcessor

__all__ = [
    "DocumentProcessor",
    "ExtractedDocument",
    "CSVDocumentProcessor",
    "DOCXDocumentProcessor",
    "JSONDocumentProcessor",
    "MarkdownDocumentProcessor",
    "PDFDocumentProcessor",
    "TextDocumentProcessor",
    "XLSXDocumentProcessor",
    "DocumentProcessorFactory",
]
