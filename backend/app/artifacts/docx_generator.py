"""DOCX generation using python-docx."""
import os
from typing import Any, Dict, List, Optional

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT

from backend.app.artifacts.base import (
    ArtifactGenerator, ArtifactFormat, ArtifactMetadata,
    ArtifactContent, DocumentSection, MIME_TYPES,
)
from backend.app.core.logging import logger


class DOCXGenerator(ArtifactGenerator):
    """Professional Word document generator."""

    @property
    def format(self) -> ArtifactFormat:
        return ArtifactFormat.DOCX

    def _add_heading(self, doc: Document, text: str, level: int = 1):
        """Add a heading with consistent styling."""
        heading = doc.add_heading(text, level=min(level, 4))
        for run in heading.runs:
            run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)

    def _add_paragraph(self, doc: Document, text: str):
        """Add a paragraph with consistent styling."""
        if not text:
            return
        for para_text in text.split("\n"):
            para_text = para_text.strip()
            if para_text:
                p = doc.add_paragraph(para_text)
                p.style.font.size = Pt(11)
                p.style.font.name = "Calibri"

    def _add_table(self, doc: Document, table_data: List[List[str]]):
        """Add a formatted table."""
        if not table_data or len(table_data) < 2:
            return
        rows = len(table_data)
        cols = max(len(r) for r in table_data)
        table = doc.add_table(rows=rows, cols=cols)
        table.style = "Light Grid Accent 1"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        for i, row_data in enumerate(table_data):
            for j, cell_text in enumerate(row_data):
                if j < cols:
                    cell = table.cell(i, j)
                    cell.text = str(cell_text)
                    for paragraph in cell.paragraphs:
                        paragraph.style.font.size = Pt(9)
                        if i == 0:
                            for run in paragraph.runs:
                                run.bold = True

    def _add_section_flowables(self, doc: Document, section: DocumentSection):
        """Add a DocumentSection to the document."""
        if section.title:
            self._add_heading(doc, section.title, section.level)
        if section.content:
            self._add_paragraph(doc, section.content)

        for table_data in section.tables:
            self._add_table(doc, table_data)

        for list_items in section.lists:
            if list_items:
                for item in list_items:
                    if section.list_type == "numbered":
                        doc.add_paragraph(item, style="List Number")
                    else:
                        doc.add_paragraph(item, style="List Bullet")

        for sub in section.sections:
            self._add_section_flowables(doc, sub)

    async def generate(
        self,
        content: ArtifactContent,
        output_path: str,
        metadata: Optional[ArtifactMetadata] = None,
    ) -> ArtifactMetadata:
        """Generate a professional Word document."""
        doc = Document()

        # Configure default style
        style = doc.styles["Normal"]
        style.font.name = "Calibri"
        style.font.size = Pt(11)

        # Title page
        title_para = doc.add_paragraph()
        title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title_para.add_run(content.title or "Untitled")
        title_run.bold = True
        title_run.font.size = Pt(28)
        title_run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)

        if content.subtitle:
            sub_para = doc.add_paragraph()
            sub_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            sub_run = sub_para.add_run(content.subtitle)
            sub_run.font.size = Pt(14)
            sub_run.font.color.rgb = RGBColor(0x4a, 0x4a, 0x6a)

        if content.author:
            author_para = doc.add_paragraph()
            author_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            author_para.add_run(f"By: {content.author}").font.size = Pt(12)

        doc.add_page_break()

        # Sections
        for section in content.sections:
            self._add_section_flowables(doc, section)
            doc.add_paragraph()  # spacing

        # Top-level tables
        for table_data in content.tables:
            self._add_table(doc, table_data)
            doc.add_paragraph()

        # Sources
        if content.sources and content.options.get("include_sources"):
            self._add_heading(doc, "References", 1)
            for i, src in enumerate(content.sources, 1):
                src_text = f"[{i}] {src.get('title', '')} - {src.get('url', src.get('source', ''))}"
                doc.add_paragraph(src_text, style="List Number")

        # Headers and footers
        for section in doc.sections:
            section.top_margin = Cm(2.5)
            section.bottom_margin = Cm(2.5)
            section.left_margin = Cm(2.5)
            section.right_margin = Cm(2.5)
            if content.footer:
                footer = section.footer
                footer.is_linked_to_previous = False
                footer_para = footer.paragraphs[0]
                footer_para.text = content.footer
                footer_para.style.font.size = Pt(8)

        doc.save(output_path)
        logger.info("DOCX generated: %s", output_path)

        file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
        if metadata is None:
            metadata = ArtifactMetadata()
        metadata.size_bytes = file_size
        metadata.mime_type = MIME_TYPES[ArtifactFormat.DOCX]
        metadata.format = ArtifactFormat.DOCX
        return metadata

    async def validate(self, file_path: str) -> Dict[str, Any]:
        """Validate a generated DOCX file."""
        result = {"valid": True, "errors": [], "warnings": []}
        if not os.path.exists(file_path):
            result["valid"] = False
            result["errors"].append("File does not exist")
            return result

        try:
            size = os.path.getsize(file_path)
            if size == 0:
                result["valid"] = False
                result["errors"].append("File is empty")
                return result

            # DOCX is a ZIP file
            import zipfile
            if not zipfile.is_zipfile(file_path):
                result["valid"] = False
                result["errors"].append("Not a valid ZIP/DOCX structure")
                return result

            with zipfile.ZipFile(file_path, "r") as zf:
                names = zf.namelist()
                if "word/document.xml" not in names:
                    result["valid"] = False
                    result["errors"].append("Missing word/document.xml")

            # Try opening with python-docx
            doc = Document(file_path)
            paragraphs = len(doc.paragraphs)
            tables = len(doc.tables)
            if paragraphs == 0 and tables == 0:
                result["warnings"].append("Document has no paragraphs or tables")
            result["paragraph_count"] = paragraphs
            result["table_count"] = tables
        except Exception as e:
            result["valid"] = False
            result["errors"].append(f"Validation error: {str(e)}")

        return result
