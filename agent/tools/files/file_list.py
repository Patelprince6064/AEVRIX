"""File List Tool for AEVRIX Agent."""
import os
from typing import Any, Dict, List, Optional

from agent.tools.base import BaseTool, ToolCategory, ToolExecutionContext, ToolPermissionLevel, ToolResult
from agent.tools.schema import ParameterSchema, ParameterType, ToolSchema


class FileListTool(BaseTool):
    """Lists files uploaded or available in the current conversation workspace."""

    def __init__(self, upload_dir: str = "data/uploads"):
        super().__init__(
            name="file_list",
            description="List all available uploaded files and datasets in the current conversation with their IDs, names, and sizes.",
            category=ToolCategory.DATA,
            permission_level=ToolPermissionLevel.SAFE,
        )
        self.upload_dir = os.path.abspath(upload_dir)

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "filter_type": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Optional filter by file type (e.g. 'csv', 'pdf', 'json', 'docx', 'xlsx', 'txt').",
                    required=False,
                ),
            },
        )

    async def execute(self, arguments: Dict[str, Any], context: Optional[ToolExecutionContext] = None) -> ToolResult:
        filter_type = (arguments.get("filter_type") or "").lower().lstrip(".")

        if not os.path.exists(self.upload_dir):
            return ToolResult.success_result(
                tool_name=self.name,
                output={"files": [], "total_files": 0, "message": "No files have been uploaded yet."},
            )

        file_items: List[Dict[str, Any]] = []
        for fname in os.listdir(self.upload_dir):
            full_p = os.path.join(self.upload_dir, fname)
            if os.path.isfile(full_p):
                ext = os.path.splitext(fname)[1].lower().lstrip(".")
                if filter_type and ext != filter_type:
                    continue
                size_bytes = os.path.getsize(full_p)
                file_items.append({
                    "id": fname,
                    "filename": fname,
                    "type": ext,
                    "size_bytes": size_bytes,
                    "size_formatted": f"{size_bytes / 1024:.1f} KB" if size_bytes < 1024 * 1024 else f"{size_bytes / (1024 * 1024):.2f} MB",
                })

        return ToolResult.success_result(
            tool_name=self.name,
            output={
                "files": file_items,
                "total_files": len(file_items),
            },
        )
