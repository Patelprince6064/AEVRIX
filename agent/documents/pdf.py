"""PDF Document Processor with Page Indexing and Metadata."""
import logging
import os
from typing import Any, Dict, List

from agent.documents.base import DocumentProcessor, ExtractedDocument

logger = logging.getLogger("nova.documents.pdf")


class PDFDocumentProcessor(DocumentProcessor):
    """Extracts text, page numbers, and structural metadata from PDF documents."""

    supported_extensions: List[str] = ["pdf"]

    def supports(self, file_type: str) -> bool:
        return file_type.lower().strip() in self.supported_extensions

    def extract(self, file_path: str, max_chars: int = 30000) -> ExtractedDocument:
        filename = os.path.basename(file_path)
        if not os.path.exists(file_path):
            return ExtractedDocument(filename=filename, file_type="pdf", content="", character_count=0)

        page_texts: List[str] = []
        total_pages = 0
        doc_metadata: Dict[str, Any] = {}

        try:
            import pypdf
            reader = pypdf.PdfReader(file_path)
            total_pages = len(reader.pages)
            if reader.metadata:
                for k, v in reader.metadata.items():
                    if v and isinstance(v, str):
                        clean_k = k.lstrip("/").lower()
                        doc_metadata[clean_k] = v

            char_count_so_far = 0
            for i, page in enumerate(reader.pages, 1):
                if char_count_so_far >= max_chars:
                    break
                text = page.extract_text() or ""
                clean_text = " ".join(text.split())
                if clean_text:
                    page_header = f"--- [Page {i}] ---"
                    page_block = f"\n\n{page_header}\n{clean_text}"
                    page_texts.append(page_block)
                    char_count_so_far += len(page_block)

        except Exception as e:
            logger.warning(f"pypdf extraction warning for {filename}: {str(e)}")
            page_texts.append(f"\n[Note: PDF text extraction encountered an issue: {str(e)}]")

        full_content = (f"# PDF Document: {filename} (Total Pages: {total_pages})\n" + "".join(page_texts))[:max_chars]

        doc = ExtractedDocument(
            filename=filename,
            file_type="pdf",
            content=full_content,
            character_count=len(full_content),
            page_count=total_pages,
            metadata=doc_metadata,
        )
        doc.chunk_content()
        return doc
