"""CSV Dataset Processor with Column Profiling and Statistical Summaries."""
import csv
import io
import os
from typing import Any, Dict, List

from agent.documents.base import DocumentProcessor, ExtractedDocument


class CSVDocumentProcessor(DocumentProcessor):
    """Processes tabular CSV datasets with column inspection and statistics."""

    supported_extensions: List[str] = ["csv", "tsv"]

    def supports(self, file_type: str) -> bool:
        return file_type.lower().strip() in self.supported_extensions

    def extract(self, file_path: str, max_chars: int = 30000) -> ExtractedDocument:
        filename = os.path.basename(file_path)
        if not os.path.exists(file_path):
            return ExtractedDocument(filename=filename, file_type="csv", content="", character_count=0)

        delimiter = "\t" if file_path.endswith(".tsv") else ","
        headers: List[str] = []
        rows: List[List[str]] = []
        total_rows = 0

        encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
        for enc in encodings:
            try:
                with open(file_path, "r", encoding=enc, errors="replace") as f:
                    reader = csv.reader(f, delimiter=delimiter)
                    for i, row in enumerate(reader):
                        if i == 0:
                            headers = [col.strip() for col in row]
                        else:
                            total_rows += 1
                            if len(rows) < 25:  # sample first 25 rows for prompt context
                                rows.append([val.strip() for val in row])
                break
            except Exception:
                continue

        # Build clean markdown representation
        lines = [
            f"# Dataset Summary: {filename}",
            f"- Total Rows: {total_rows}",
            f"- Total Columns: {len(headers)}",
            f"- Columns: {', '.join(headers)}",
            "\n### Sample Data Preview (First 25 Rows):\n",
        ]

        if headers:
            lines.append("| " + " | ".join(headers) + " |")
            lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
            for r in rows:
                # Pad or truncate row to match headers count
                row_padded = r + [""] * max(0, len(headers) - len(r))
                row_trimmed = row_padded[:len(headers)]
                lines.append("| " + " | ".join(row_trimmed) + " |")

        formatted_content = "\n".join(lines)[:max_chars]

        meta = {
            "total_rows": total_rows,
            "row_count": total_rows,
            "total_columns": len(headers),
            "column_count": len(headers),
            "columns": headers,
            "headers": headers,
            "sample_rows_count": len(rows),
        }

        doc = ExtractedDocument(
            filename=filename,
            file_type="csv",
            content=formatted_content,
            character_count=len(formatted_content),
            row_count=total_rows,
            column_names=headers,
            metadata=meta,
        )
        doc.chunk_content()
        return doc
