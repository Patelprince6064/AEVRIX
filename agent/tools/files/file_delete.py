"""File Delete Tool for AEVRIX Agent."""
import os
from typing import Any, Dict, Optional

from agent.tools.base import BaseTool, ToolCategory, ToolExecutionContext, ToolPermissionLevel, ToolResult
from agent.tools.schema import ParameterSchema, ParameterType, ToolSchema


class FileDeleteTool(BaseTool):
    """Deletes an uploaded file after user confirmation."""

    def __init__(self, upload_dir: str = "data/uploads"):
        super().__init__(
            name="file_delete",
            description="Delete an uploaded file from disk storage (requires explicit confirmation).",
            category=ToolCategory.DATA,
            permission_level=ToolPermissionLevel.RESTRICTED,
        )
        self.upload_dir = os.path.abspath(upload_dir)

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "file_path_or_id": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Filename, file ID, or path of the file to delete.",
                    required=True,
                ),
            },
        )

    def _resolve_file_path(self, target: str) -> Optional[str]:
        if os.path.isabs(target) and os.path.exists(target):
            return target
        direct_path = os.path.join(self.upload_dir, os.path.basename(target))
        if os.path.exists(direct_path):
            return direct_path
        if os.path.exists(self.upload_dir):
            for fname in os.listdir(self.upload_dir):
                if target.lower() in fname.lower():
                    return os.path.join(self.upload_dir, fname)
        return None

    async def execute(self, arguments: Dict[str, Any], context: Optional[ToolExecutionContext] = None) -> ToolResult:
        target = arguments.get("file_path_or_id", "").strip()
        if not target:
            return ToolResult.error_result(tool_name=self.name, error="Missing required parameter 'file_path_or_id'.")

        full_path = self._resolve_file_path(target)
        if not full_path or not os.path.exists(full_path):
            return ToolResult.error_result(tool_name=self.name, error=f"File '{target}' was not found.")

        filename = os.path.basename(full_path)
        try:
            os.remove(full_path)
            return ToolResult.success_result(
                tool_name=self.name,
                output={"success": True, "filename": filename, "message": f"File '{filename}' was permanently deleted."},
            )
        except OSError as e:
            return ToolResult.error_result(tool_name=self.name, error=f"Failed to delete file '{filename}': {str(e)}")
