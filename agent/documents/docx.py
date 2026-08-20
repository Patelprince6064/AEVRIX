"""DOCX Word Document Processor with Heading and Table Extraction."""
import logging
import os
from typing import Any, Dict, List

from agent.documents.base import DocumentProcessor, ExtractedDocument

logger = logging.getLogger("nova.documents.docx")


class DOCXDocumentProcessor(DocumentProcessor):
    """Processes Microsoft Word (.docx) documents, preserving headings, paragraphs, and tables."""

    supported_extensions: List[str] = ["docx"]

    def supports(self, file_type: str) -> bool:
        return file_type.lower().strip() in self.supported_extensions

    def extract(self, file_path: str, max_chars: int = 30000) -> ExtractedDocument:
        filename = os.path.basename(file_path)
        if not os.path.exists(file_path):
            return ExtractedDocument(filename=filename, file_type="docx", content="", character_count=0)

        chunks: List[str] = []
        heading_count = 0
        paragraph_count = 0
        table_count = 0

        try:
            import docx
            doc = docx.Document(file_path)

            for para in doc.paragraphs:
                text = para.text.strip()
                if not text:
                    continue
                paragraph_count += 1
                style_name = getattr(para.style, "name", "").lower()
                if "heading" in style_name:
                    heading_count += 1
                    chunks.append(f"\n\n### {text}\n")
                else:
                    chunks.append(f"\n{text}")

            # Extract tables
            for tbl in doc.tables:
                table_count += 1
                table_rows = []
                for row in tbl.rows:
                    row_cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                    table_rows.append("| " + " | ".join(row_cells) + " |")

                if table_rows:
                    chunks.append("\n\n" + "\n".join(table_rows) + "\n")

        except Exception as e:
            logger.warning(f"python-docx extraction warning for {filename}: {str(e)}")
            chunks.append(f"\n[Note: DOCX extraction encountered an issue: {str(e)}]")

        full_content = (f"# Word Document: {filename}\n" + "".join(chunks))[:max_chars]

        meta = {
            "paragraphs": paragraph_count,
            "headings": heading_count,
            "tables": table_count,
        }

        extracted = ExtractedDocument(
            filename=filename,
            file_type="docx",
            content=full_content,
            character_count=len(full_content),
            metadata=meta,
        )
        extracted.chunk_content()
        return extracted
