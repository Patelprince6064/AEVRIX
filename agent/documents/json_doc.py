"""JSON Document Processor with Structure Normalization."""
import json
import os
from typing import Any, Dict, List

from agent.documents.base import DocumentProcessor, ExtractedDocument


class JSONDocumentProcessor(DocumentProcessor):
    """Processes structured JSON documents and configuration files."""

    supported_extensions: List[str] = ["json"]

    def supports(self, file_type: str) -> bool:
        return file_type.lower().strip() in self.supported_extensions

    def extract(self, file_path: str, max_chars: int = 30000) -> ExtractedDocument:
        filename = os.path.basename(file_path)
        if not os.path.exists(file_path):
            return ExtractedDocument(filename=filename, file_type="json", content="", character_count=0)

        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                data = json.load(f)
        except Exception as e:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                raw_text = f.read(max_chars)
            return ExtractedDocument(
                filename=filename,
                file_type="json",
                content=f"# JSON File (Raw text - parse warning: {str(e)}):\n```json\n{raw_text}\n```",
                character_count=len(raw_text),
                metadata={"error": str(e)},
            )

        meta = {}
        if isinstance(data, list):
            meta["item_count"] = len(data)
            meta["root_type"] = "array"
            # Format preview of array
            formatted_json = json.dumps(data[:20], indent=2)
            header = f"# JSON Array Dataset: {filename} (Total items: {len(data)}, showing first 20)\n\n"
        elif isinstance(data, dict):
            meta["key_count"] = len(data)
            meta["root_type"] = "object"
            meta["keys"] = list(data.keys())[:30]
            meta["top_level_keys"] = list(data.keys())[:30]
            formatted_json = json.dumps(data, indent=2)
            header = f"# JSON Object: {filename} (Top-level keys: {', '.join(list(data.keys())[:15])})\n\n"
        else:
            formatted_json = json.dumps(data, indent=2)
            header = f"# JSON Document: {filename}\n\n"

        content = (header + "```json\n" + formatted_json + "\n```")[:max_chars]

        doc = ExtractedDocument(
            filename=filename,
            file_type="json",
            content=content,
            character_count=len(content),
            metadata=meta,
        )
        doc.chunk_content()
        return doc
