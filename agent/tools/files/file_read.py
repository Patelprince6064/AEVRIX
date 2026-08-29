"""File Read Tool for AEVRIX Agent."""
import os
from typing import Any, Dict, Optional

from agent.documents.factory import DocumentProcessorFactory
from agent.tools.base import BaseTool, ToolCategory, ToolExecutionContext, ToolPermissionLevel, ToolResult
from agent.tools.schema import ParameterSchema, ParameterType, ToolSchema


class FileReadTool(BaseTool):
    """Reads and extracts structured text content from supported documents."""

    def __init__(self, upload_dir: str = "data/uploads", max_chars: int = 30000):
        super().__init__(
            name="file_read",
            description="Read and extract structured content from an uploaded document (TXT, CSV, JSON, PDF, DOCX, XLSX, Markdown) with safety limits.",
            category=ToolCategory.DATA,
            permission_level=ToolPermissionLevel.SAFE,
        )
        self.upload_dir = os.path.abspath(upload_dir)
        self.max_chars = max_chars

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "file_path_or_id": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Filename, file ID, or path of the document to read.",
                    required=True,
                ),
                "max_characters": ParameterSchema(
                    type=ParameterType.INTEGER,
                    description="Optional maximum characters to extract (default: 30,000).",
                    required=False,
                ),
            },
        )

    def _resolve_file_path(self, target: str) -> Optional[str]:
        if not target:
            return None
        target = target.strip().replace('"', '').replace("'", "")
        if os.path.isabs(target) and os.path.exists(target) and os.path.isfile(target):
            return target

        # Check workspace relative path
        workspace_path = os.path.abspath(target)
        if os.path.exists(workspace_path) and os.path.isfile(workspace_path):
            return workspace_path

        # Check in upload directory
        direct_path = os.path.join(self.upload_dir, target)
        if os.path.exists(direct_path) and os.path.isfile(direct_path):
            return direct_path

        # Check in generated directory
        generated_dir = os.path.abspath("data/generated")
        gen_path = os.path.join(generated_dir, target)
        if os.path.exists(gen_path) and os.path.isfile(gen_path):
            return gen_path

        clean_target = os.path.basename(target.replace("\\", "/"))
        for search_dir in [self.upload_dir, generated_dir, os.path.abspath(".")]:
            if os.path.exists(search_dir):
                try:
                    for fname in os.listdir(search_dir):
                        if clean_target.lower() == fname.lower() or (len(clean_target) > 3 and clean_target.lower() in fname.lower()):
                            full = os.path.join(search_dir, fname)
                            if os.path.isfile(full):
                                return full
                except Exception:
                    continue
        return None

    async def execute(self, arguments: Dict[str, Any], context: Optional[ToolExecutionContext] = None) -> ToolResult:
        target = arguments.get("file_path_or_id", "").strip()
        if not target:
            return ToolResult.error_result(tool_name=self.name, error="Missing required parameter 'file_path_or_id'.")

        full_path = self._resolve_file_path(target)
        if not full_path or not os.path.exists(full_path):
            return ToolResult.error_result(tool_name=self.name, error=f"File '{target}' was not found.")

        char_limit = int(arguments.get("max_characters") or self.max_chars)
        extracted = DocumentProcessorFactory.extract_document(full_path, max_chars=char_limit)

        return ToolResult.success_result(
            tool_name=self.name,
            output={
                "filename": extracted.filename,
                "file_type": extracted.file_type,
                "character_count": extracted.character_count,
                "page_count": extracted.page_count,
                "row_count": extracted.row_count,
                "metadata": extracted.metadata,
                "content": extracted.content,
            },
        )
