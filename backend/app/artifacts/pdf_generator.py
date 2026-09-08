"""PDF generation using ReportLab."""
import os
from typing import Any, Dict, List, Optional

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, ListFlowable, ListItem, Image,
)
from reportlab.platypus.tableofcontents import TableOfContents

from backend.app.artifacts.base import (
    ArtifactGenerator, ArtifactFormat, ArtifactMetadata,
    ArtifactContent, DocumentSection, MIME_TYPES,
)
from backend.app.core.logging import logger


class PDFGenerator(ArtifactGenerator):
    """Professional PDF document generator."""

    @property
    def format(self) -> ArtifactFormat:
        return ArtifactFormat.PDF

    def _build_styles(self) -> Dict[str, ParagraphStyle]:
        base = getSampleStyleSheet()
        styles = {
            "title": ParagraphStyle(
                "CustomTitle", parent=base["Title"],
                fontSize=28, leading=34, spaceAfter=20,
                alignment=TA_CENTER, textColor=colors.HexColor("#1a1a2e"),
            ),
            "subtitle": ParagraphStyle(
                "CustomSubtitle", parent=base["Normal"],
                fontSize=14, leading=18, spaceAfter=30,
                alignment=TA_CENTER, textColor=colors.HexColor("#4a4a6a"),
            ),
            "heading1": ParagraphStyle(
                "CustomH1", parent=base["Heading1"],
                fontSize=20, leading=26, spaceBefore=24, spaceAfter=12,
                textColor=colors.HexColor("#1a1a2e"),
            ),
            "heading2": ParagraphStyle(
                "CustomH2", parent=base["Heading2"],
                fontSize=16, leading=22, spaceBefore=18, spaceAfter=8,
                textColor=colors.HexColor("#2d2d4e"),
            ),
            "heading3": ParagraphStyle(
                "CustomH3", parent=base["Heading3"],
                fontSize=13, leading=18, spaceBefore=14, spaceAfter=6,
                textColor=colors.HexColor("#3d3d5e"),
            ),
            "body": ParagraphStyle(
                "CustomBody", parent=base["Normal"],
                fontSize=11, leading=16, spaceAfter=8,
                alignment=TA_JUSTIFY,
            ),
            "footer": ParagraphStyle(
                "CustomFooter", parent=base["Normal"],
                fontSize=8, leading=10, textColor=colors.grey,
                alignment=TA_CENTER,
            ),
            "source": ParagraphStyle(
                "SourceStyle", parent=base["Normal"],
                fontSize=9, leading=12, textColor=colors.HexColor("#666666"),
                spaceBefore=4, spaceAfter=4,
            ),
        }
        return styles

    def _make_on_page(self, content: ArtifactContent):
        """Create an on_page callback for header and footer."""
        def on_page(canvas, doc_obj):
            canvas.saveState()
            # Header
            if content.title:
                canvas.setFont("Helvetica", 8)
                canvas.setFillColor(colors.grey)
                canvas.drawString(doc_obj.leftMargin, A4[1] - 30, content.title)
            # Footer
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor(colors.grey)
            page_num = canvas.getPageNumber()
            text = f"Page {page_num}"
            canvas.drawCentredString(A4[0] / 2, 20, text)
            if content.footer:
                canvas.drawString(doc_obj.leftMargin, 20, content.footer)
            canvas.restoreState()
        return on_page

    def _build_section_flowables(
        self, section: DocumentSection, styles: Dict[str, ParagraphStyle]
    ) -> List:
        """Convert a DocumentSection to ReportLab flowables."""
        flowables = []
        heading_key = f"heading{min(section.level, 3)}"
        if section.title:
            flowables.append(Paragraph(section.title, styles[heading_key]))
            flowables.append(Spacer(1, 6))
        if section.content:
            for para in section.content.split("\n"):
                para = para.strip()
                if para:
                    flowables.append(Paragraph(para, styles["body"]))

        for table_data in section.tables:
            if table_data and len(table_data) > 1:
                t = Table(table_data, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8f8f8")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
                    ("FONTSIZE", (0, 1), (-1, -1), 9),
                    ("TOPPADDING", (0, 1), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 1), (-1, -1), 6),
                ]))
                flowables.append(Spacer(1, 10))
                flowables.append(t)
                flowables.append(Spacer(1, 10))

        for list_items in section.lists:
            if list_items:
                bullet_style = styles["body"]
                list_flowable_items = [
                    ListItem(Paragraph(item, bullet_style))
                    for item in list_items
                ]
                flowables.append(ListFlowable(
                    list_flowable_items,
                    bulletType="bullet" if section.list_type == "bullet" else "1",
                ))
                flowables.append(Spacer(1, 8))

        for sub in section.sections:
            flowables.extend(self._build_section_flowables(sub, styles))

        return flowables

    async def generate(
        self,
        content: ArtifactContent,
        output_path: str,
        metadata: Optional[ArtifactMetadata] = None,
    ) -> ArtifactMetadata:
        """Generate a professional PDF document."""
        styles = self._build_styles()
        doc = SimpleDocTemplate(
            output_path, pagesize=A4,
            rightMargin=2 * cm, leftMargin=2 * cm,
            topMargin=2.5 * cm, bottomMargin=2.5 * cm,
        )

        story = []

        # Title page
        story.append(Spacer(1, 3 * inch))
        story.append(Paragraph(content.title or "Untitled", styles["title"]))
        if content.subtitle:
            story.append(Paragraph(content.subtitle, styles["subtitle"]))
        if content.author:
            story.append(Paragraph(f"By: {content.author}", styles["subtitle"]))
        story.append(PageBreak())

        # Table of Contents
        if content.options.get("include_toc"):
            toc = TableOfContents()
            story.append(toc)
            story.append(PageBreak())

        # Sections
        for section in content.sections:
            section_flowables = self._build_section_flowables(section, styles)
            story.extend(section_flowables)
            story.append(Spacer(1, 12))

        # Top-level tables
        for table_data in content.tables:
            if table_data and len(table_data) > 1:
                t = Table(table_data, repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a1a2e")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cccccc")),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]))
                story.append(Spacer(1, 10))
                story.append(t)

        # Sources / References
        if content.sources and content.options.get("include_sources"):
            story.append(Spacer(1, 20))
            story.append(Paragraph("References", styles["heading1"]))
            for i, src in enumerate(content.sources, 1):
                src_text = f"[{i}] {src.get('title', '')} - {src.get('url', src.get('source', ''))}"
                story.append(Paragraph(src_text, styles["source"]))

        # Build with header/footer callbacks
        on_page = self._make_on_page(content)
        doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
        logger.info("PDF generated: %s", output_path)

        # Return metadata
        file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
        if metadata is None:
            metadata = ArtifactMetadata()
        metadata.size_bytes = file_size
        metadata.mime_type = MIME_TYPES[ArtifactFormat.PDF]
        metadata.format = ArtifactFormat.PDF
        return metadata

    async def validate(self, file_path: str) -> Dict[str, Any]:
        """Validate a generated PDF file."""
        result = {"valid": True, "errors": [], "warnings": []}
        if not os.path.exists(file_path):
            result["valid"] = False
            result["errors"].append("File does not exist")
            return result

        try:
            with open(file_path, "rb") as f:
                header = f.read(5)
                if header != b"%PDF-":
                    result["valid"] = False
                    result["errors"].append("Invalid PDF header")

            size = os.path.getsize(file_path)
            if size == 0:
                result["valid"] = False
                result["errors"].append("File is empty")

            # Try to read with pypdf
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            pages = len(reader.pages)
            if pages == 0:
                result["valid"] = False
                result["errors"].append("PDF has no pages")
            result["page_count"] = pages
        except Exception as e:
            result["valid"] = False
            result["errors"].append(f"Validation error: {str(e)}")

        return result
