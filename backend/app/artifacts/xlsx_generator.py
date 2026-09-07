"""XLSX generation using openpyxl."""
import os
from typing import Any, Dict, List, Optional

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from backend.app.artifacts.base import (
    ArtifactGenerator, ArtifactFormat, ArtifactMetadata,
    ArtifactContent, MIME_TYPES,
)
from backend.app.artifacts.security import ArtifactSecurity
from backend.app.core.logging import logger


class XLSXGenerator(ArtifactGenerator):
    """Professional Excel workbook generator."""

    @property
    def format(self) -> ArtifactFormat:
        return ArtifactFormat.XLSX

    def _style_header_row(self, ws, row_num: int, col_count: int):
        """Apply header styling to a row."""
        header_fill = PatternFill(start_color="1a1a2e", end_color="1a1a2e", fill_type="solid")
        header_font = Font(bold=True, color="FFFFFF", size=10)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )
        for col in range(1, col_count + 1):
            cell = ws.cell(row=row_num, column=col)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin_border

    def _auto_width(self, ws):
        """Auto-adjust column widths based on content."""
        for col_cells in ws.columns:
            max_length = 0
            col_letter = get_column_letter(col_cells[0].column)
            for cell in col_cells:
                try:
                    val = str(cell.value or "")
                    max_length = max(max_length, len(val))
                except Exception:
                    pass
            ws.column_dimensions[col_letter].width = min(max_length + 3, 50)

    def _write_sheet_data(self, ws, headers: List[str], rows: List[List[Any]]):
        """Write headers and data rows to a worksheet."""
        # Headers
        for col_idx, header in enumerate(headers, 1):
            ws.cell(row=1, column=col_idx, value=ArtifactSecurity.sanitize_for_xlsx(str(header)))
        self._style_header_row(ws, 1, len(headers))

        # Data rows
        for row_idx, row_data in enumerate(rows, 2):
            for col_idx, value in enumerate(row_data, 1):
                sanitized = ArtifactSecurity.sanitize_for_xlsx(str(value)) if isinstance(value, str) else value
                ws.cell(row=row_idx, column=col_idx, value=sanitized)

        self._auto_width(ws)
        ws.freeze_panes = "A2"

    async def generate(
        self,
        content: ArtifactContent,
        output_path: str,
        metadata: Optional[ArtifactMetadata] = None,
    ) -> ArtifactMetadata:
        """Generate a professional Excel workbook."""
        wb = Workbook()
        # Remove default sheet
        wb.remove(wb.active)

        # If content has tables, create sheets for each
        if content.tables:
            for idx, table_data in enumerate(content.tables):
                if not table_data or len(table_data) < 1:
                    continue
                ws = wb.create_sheet(title=f"Sheet{idx + 1}")
                headers = table_data[0] if table_data else []
                rows = table_data[1:] if len(table_data) > 1 else []
                self._write_sheet_data(ws, [str(h) for h in headers], rows)

        # If content has sections, create a summary sheet from section data
        if not content.tables and content.sections:
            ws = wb.create_sheet(title="Summary")
            headers = ["Section", "Title", "Content Preview"]
            rows = []
            for section in content.sections:
                preview = (section.content[:200] + "...") if len(section.content) > 200 else section.content
                rows.append([
                    f"Level {section.level}",
                    section.title,
                    preview.replace("\n", " "),
                ])
            self._write_sheet_data(ws, headers, rows)

        # If no content at all, create a single empty sheet
        if not wb.sheetnames:
            ws = wb.create_sheet(title="Data")
            ws.cell(row=1, column=1, value="No data available")

        # Add metadata sheet
        ws_meta = wb.create_sheet(title="Metadata")
        meta_headers = ["Property", "Value"]
        meta_rows = [
            ["Title", content.title],
            ["Author", content.author],
            ["Generated", str(metadata.created_at if metadata else "")],
            ["Sections", str(len(content.sections))],
            ["Tables", str(len(content.tables))],
            ["Sources", str(len(content.sources))],
        ]
        self._write_sheet_data(ws_meta, meta_headers, meta_rows)

        wb.save(output_path)
        logger.info("XLSX generated: %s", output_path)

        file_size = os.path.getsize(output_path) if os.path.exists(output_path) else 0
        if metadata is None:
            metadata = ArtifactMetadata()
        metadata.size_bytes = file_size
        metadata.mime_type = MIME_TYPES[ArtifactFormat.XLSX]
        metadata.format = ArtifactFormat.XLSX
        metadata.sheet_count = len(wb.sheetnames)
        return metadata

    async def validate(self, file_path: str) -> Dict[str, Any]:
        """Validate a generated XLSX file."""
        result = {"valid": True, "errors": [], "warnings": []}
        if not os.path.exists(file_path):
            result["valid"] = False
            result["errors"].append("File does not exist")
            return result

        try:
            from openpyxl import load_workbook
            size = os.path.getsize(file_path)
            if size == 0:
                result["valid"] = False
                result["errors"].append("File is empty")
                return result

            wb = load_workbook(file_path, read_only=True)
            sheets = wb.sheetnames
            if not sheets:
                result["valid"] = False
                result["errors"].append("Workbook has no worksheets")
                return result

            total_rows = 0
            for name in sheets:
                ws = wb[name]
                total_rows += ws.max_row or 0

            result["sheet_count"] = len(sheets)
            result["total_rows"] = total_rows
            wb.close()
        except Exception as e:
            result["valid"] = False
            result["errors"].append(f"Validation error: {str(e)}")

        return result
