"""PPTX generation using python-pptx."""
import os
from typing import Any, Dict, List, Optional

from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

from backend.app.artifacts.base import (
    ArtifactGenerator, ArtifactFormat, ArtifactMetadata,
    ArtifactContent, DocumentSection, MIME_TYPES,
)
from backend.app.core.logging import logger


class PPTXGenerator(ArtifactGenerator):
    """Professional PowerPoint presentation generator."""

    @property
    def format(self) -> ArtifactFormat:
        return ArtifactFormat.PPTX

    def _set_text(self, text_frame, text: str, font_size: int = 18, bold: bool = False, color=None):
        """Set text in a text frame with formatting."""
        text_frame.clear()
        p = text_frame.paragraphs[0]
        p.text = text
        p.font.size = Pt(font_size)
        p.font.bold = bold
        if color:
            p.font.color.rgb = color

    def _add_title_slide(self, prs: Presentation, content: ArtifactContent):
        """Add a title slide."""
        slide_layout = prs.slide_layouts[0]  # Title slide
        slide = prs.slides.add_slide(slide_layout)
        title = slide.shapes.title
        subtitle = slide.placeholders[1]

        self._set_text(title.text_frame, content.title or "Untitled", 36, True,
                        RGBColor(0x1a, 0x1a, 0x2e))
        if content.subtitle:
            self._set_text(subtitle.text_frame, content.subtitle, 18, False,
                            RGBColor(0x4a, 0x4a, 0x6a))
        elif content.author:
            self._set_text(subtitle.text_frame, f"By: {content.author}", 16, False,
                            RGBColor(0x66, 0x66, 0x88))
        return slide

    def _add_section_slide(self, prs: Presentation, title: str):
        """Add a section divider slide."""
        slide_layout = prs.slide_layouts[2]  # Section header
        slide = prs.slides.add_slide(slide_layout)
        title_shape = slide.shapes.title
        self._set_text(title_shape.text_frame, title, 32, True,
                        RGBColor(0x1a, 0x1a, 0x2e))
        return slide

    def _add_content_slide(self, prs: Presentation, section: DocumentSection):
        """Add a content slide from a DocumentSection."""
        slide_layout = prs.slide_layouts[1]  # Title + content
        slide = prs.slides.add_slide(slide_layout)

        # Title
        title_shape = slide.shapes.title
        if title_shape:
            self._set_text(title_shape.text_frame, section.title, 24, True,
                            RGBColor(0x1a, 0x1a, 0x2e))

        # Content
        body_shape = slide.placeholders[1]
        if body_shape and section.content:
            tf = body_shape.text_frame
            tf.clear()
            lines = section.content.split("\n")
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                if i == 0:
                    p = tf.paragraphs[0]
                else:
                    p = tf.add_paragraph()
                p.text = line
                p.font.size = Pt(16)
                p.space_after = Pt(6)

        # Add tables if present
        if section.tables:
            for table_data in section.tables:
                if table_data and len(table_data) >= 2:
                    rows = len(table_data)
                    cols = max(len(r) for r in table_data)
                    left = Inches(0.5)
                    top = Inches(4.5)
                    width = Inches(9)
                    height = Inches(0.3 * rows)
                    tbl_shape = slide.shapes.add_table(rows, cols, left, top, width, height)
                    tbl = tbl_shape.table
                    for i, row_data in enumerate(table_data):
                        for j, cell_val in enumerate(row_data):
                            if j < cols:
                                cell = tbl.cell(i, j)
                                cell.text = str(cell_val)
                                for paragraph in cell.text_frame.paragraphs:
                                    paragraph.font.size = Pt(10)
                                    if i == 0:
                                        paragraph.font.bold = True

        # Speaker notes
        if section.metadata.get("notes"):
            notes_slide = slide.notes_slide
            notes_slide.notes_text_frame.text = section.metadata["notes"]

        return slide

    def _add_table_slide(self, prs: Presentation, title: str, table_data: List[List[str]]):
        """Add a slide with a table."""
        slide_layout = prs.slide_layouts[5]  # Title only
        slide = prs.slides.add_slide(slide_layout)
        title_shape = slide.shapes.title
        if title_shape:
            self._set_text(title_shape.text_frame, title, 24, True,
                            RGBColor(0x1a, 0x1a, 0x2e))

        if table_data and len(table_data) >= 2:
            rows = len(table_data)
            cols = max(len(r) for r in table_data)
            left = Inches(0.5)
            top = Inches(1.5)
            width = Inches(9)
            height = Inches(0.3 * rows)
            tbl_shape = slide.shapes.add_table(rows, cols, left, top, width, height)
            tbl = tbl_shape.table
            for i, row_data in enumerate(table_data):
                for j, cell_val in enumerate(row_data):
                    if j < cols:
                        cell = tbl.cell(i, j)
                        cell.text = str(cell_val)
                        for paragraph in cell.text_frame.paragraphs:
                            paragraph.font.size = Pt(10)
                            if i == 0:
                                paragraph.font.bold = True
        return slide

    async def generate(
        self,
        content: ArtifactContent,
        output_path: str,
        metadata: Optional[ArtifactMetadata] = None,
    ) -> ArtifactMetadata:
        """Generate a professional PowerPoint presentation."""
        prs = Presentation()
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

        # Title slide
        self._add_title_slide(prs, content)

        # Content slides from sections
        for section in content.sections:
            # Use section as a section header if it has sub-sections or content
            if section.sections:
                self._add_section_slide(prs, section.title)
                for sub in section.sections:
                    self._add_content_slide(prs, sub)
            elif section.content or section.tables:
                self._add_content_slide(prs, section)
            else:
                # Section-only slide
                self._add_section_slide(prs, section.title)

        # Table slides
        for idx, table_data in enumerate(content.tables):
            if table_data:
                self._add_table_slide(prs, f"Table {idx + 1}", table_data)

        # Summary/Q&A slide
        summary_slide = prs.slides.add_slide(prs.slide_layouts[2])
        title_shape = summary_slide.shapes.title
        if title_shape:
            self._set_text(title_shape.text_frame, "Thank You", 32, True,
                            RGBColor(0x1a, 0x1a, 0x2e))

        prs.save(output_path)
        logger.info("PPTX generated: %s", output_path)

        file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
        if metadata is None:
            metadata = ArtifactMetadata()
        metadata.size_bytes = file_size
        metadata.mime_type = MIME_TYPES[ArtifactFormat.PPTX]
        metadata.format = ArtifactFormat.PPTX
        metadata.slide_count = len(prs.slides)
        return metadata

    async def validate(self, file_path: str) -> Dict[str, Any]:
        """Validate a generated PPTX file."""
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

            prs = Presentation(file_path)
            slides = len(prs.slides)
            if slides == 0:
                result["valid"] = False
                result["errors"].append("Presentation has no slides")
                return result

            result["slide_count"] = slides
        except Exception as e:
            result["valid"] = False
            result["errors"].append(f"Validation error: {str(e)}")

        return result
