"""Excel Spreadsheet Processor with Multi-Sheet Inspection."""
import logging
import os
from typing import Any, Dict, List

from agent.documents.base import DocumentProcessor, ExtractedDocument

logger = logging.getLogger("nova.documents.xlsx")


class XLSXDocumentProcessor(DocumentProcessor):
    """Processes Microsoft Excel (.xlsx) spreadsheets, extracting sheet names, tables, and dimensions."""

    supported_extensions: List[str] = ["xlsx", "xls"]

    def supports(self, file_type: str) -> bool:
        return file_type.lower().strip() in self.supported_extensions

    def extract(self, file_path: str, max_chars: int = 30000) -> ExtractedDocument:
        filename = os.path.basename(file_path)
        if not os.path.exists(file_path):
            return ExtractedDocument(filename=filename, file_type="xlsx", content="", character_count=0)

        sheet_names: List[str] = []
        chunks: List[str] = []
        total_rows_all_sheets = 0

        try:
            import openpyxl
            wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
            sheet_names = wb.sheetnames

            for sheet_name in sheet_names[:5]:  # Process up to first 5 sheets
                ws = wb[sheet_name]
                chunks.append(f"\n\n### Sheet: '{sheet_name}' (Max Rows: {ws.max_row}, Max Cols: {ws.max_column})\n")

                headers = []
                sample_rows = []
                for i, row in enumerate(ws.iter_rows(values_only=True), 1):
                    total_rows_all_sheets += 1
                    clean_row = [str(cell) if cell is not None else "" for cell in row]
                    if not any(clean_row):
                        continue

                    if not headers:
                        headers = clean_row
                    elif len(sample_rows) < 15:
                        sample_rows.append(clean_row)

                if headers:
                    chunks.append("| " + " | ".join(headers) + " |")
                    chunks.append("| " + " | ".join(["---"] * len(headers)) + " |")
                    for r in sample_rows:
                        # Pad or trim
                        r_padded = r + [""] * max(0, len(headers) - len(r))
                        chunks.append("| " + " | ".join(r_padded[:len(headers)]) + " |")

            wb.close()

        except Exception as e:
            logger.warning(f"openpyxl extraction warning for {filename}: {str(e)}")
            chunks.append(f"\n[Note: Excel spreadsheet extraction encountered an issue: {str(e)}]")

        full_content = (f"# Excel Workbook: {filename} (Sheets: {', '.join(sheet_names)})\n" + "".join(chunks))[:max_chars]

        meta = {
            "sheet_count": len(sheet_names),
            "sheets": sheet_names,
            "total_rows_estimated": total_rows_all_sheets,
        }

        extracted = ExtractedDocument(
            filename=filename,
            file_type="xlsx",
            content=full_content,
            character_count=len(full_content),
            row_count=total_rows_all_sheets,
            metadata=meta,
        )
        extracted.chunk_content()
        return extracted
