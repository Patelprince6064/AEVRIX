"""File Info Tool for AEVRIX Agent."""
import os
from typing import Any, Dict, Optional

from agent.documents.factory import DocumentProcessorFactory
from agent.tools.base import BaseTool, ToolCategory, ToolExecutionContext, ToolPermissionLevel, ToolResult
from agent.tools.schema import ParameterSchema, ParameterType, ToolSchema


class FileInfoTool(BaseTool):
    """Retrieves document structural metadata without dumping the entire file body."""

    def __init__(self, upload_dir: str = "data/uploads"):
        super().__init__(
            name="file_info",
            description="Inspect structural metadata of an uploaded file (e.g. CSV columns & row count, PDF page count, Word headings, Excel sheets) without loading all content.",
            category=ToolCategory.DATA,
            permission_level=ToolPermissionLevel.SAFE,
        )
        self.upload_dir = os.path.abspath(upload_dir)

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "file_path_or_id": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Filename, file ID, or relative path of the file to inspect.",
                    required=True,
                ),
            },
        )

    def _resolve_file_path(self, target: str) -> Optional[str]:
        if not target:
            return None
        if os.path.isabs(target) and os.path.exists(target):
            return target
        clean_target = os.path.basename(target.strip().replace("\\", "/"))
        direct_path = os.path.join(self.upload_dir, clean_target)
        if os.path.exists(direct_path):
            return direct_path
        if os.path.exists(self.upload_dir):
            for fname in os.listdir(self.upload_dir):
                if clean_target.lower() == fname.lower() or clean_target.lower() in fname.lower() or (len(clean_target) > 4 and fname.lower() in clean_target.lower()):
                    return os.path.join(self.upload_dir, fname)
        return None

    async def execute(self, arguments: Dict[str, Any], context: Optional[ToolExecutionContext] = None) -> ToolResult:
        target = arguments.get("file_path_or_id", "").strip()
        if not target:
            return ToolResult.error_result(tool_name=self.name, error="Missing required parameter 'file_path_or_id'.")

        full_path = self._resolve_file_path(target)
        if not full_path or not os.path.exists(full_path):
            return ToolResult.error_result(tool_name=self.name, error=f"File '{target}' was not found.")

        size_bytes = os.path.getsize(full_path)
        filename = os.path.basename(full_path)
        ext = os.path.splitext(filename)[1].lower().lstrip(".")

        # Extract structured metadata with small character cap
        extracted = DocumentProcessorFactory.extract_document(full_path, max_chars=3000)

        info_dict = {
            "filename": filename,
            "file_type": ext,
            "size_bytes": size_bytes,
            "size_formatted": f"{size_bytes / 1024:.1f} KB" if size_bytes < 1024 * 1024 else f"{size_bytes / (1024 * 1024):.2f} MB",
            "page_count": extracted.page_count,
            "row_count": extracted.row_count,
            "column_names": extracted.column_names,
            "metadata": extracted.metadata,
        }

        return ToolResult.success_result(tool_name=self.name, output=info_dict)
