"""File Search Tool for AEVRIX Agent."""
import os
from typing import Any, Dict, List, Optional

from agent.documents.factory import DocumentProcessorFactory
from agent.tools.base import BaseTool, ToolCategory, ToolExecutionContext, ToolPermissionLevel, ToolResult
from agent.tools.schema import ParameterSchema, ParameterType, ToolSchema


class FileSearchTool(BaseTool):
    """Searches within uploaded document chunks for specific query terms."""

    def __init__(self, upload_dir: str = "data/uploads"):
        super().__init__(
            name="file_search",
            description="Search for specific keywords, sections, or topics inside an uploaded document without loading the full text into context.",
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
                    description="Filename, file ID, or path of the document to search within.",
                    required=True,
                ),
                "query": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Keywords or search query to locate inside the file.",
                    required=True,
                ),
                "max_results": ParameterSchema(
                    type=ParameterType.INTEGER,
                    description="Maximum matching snippets to return (default: 5).",
                    required=False,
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
        query = arguments.get("query", "").strip()
        max_results = int(arguments.get("max_results") or 5)

        if not target or not query:
            return ToolResult.error_result(tool_name=self.name, error="Both 'file_path_or_id' and 'query' parameters are required.")

        full_path = self._resolve_file_path(target)
        if not full_path or not os.path.exists(full_path):
            return ToolResult.error_result(tool_name=self.name, error=f"File '{target}' was not found.")

        extracted = DocumentProcessorFactory.extract_document(full_path, max_chars=100000)
        matches = extracted.search_chunks(query=query, max_results=max_results)

        return ToolResult.success_result(
            tool_name=self.name,
            output={
                "filename": extracted.filename,
                "query": query,
                "matches_found": len(matches),
                "snippets": matches,
            },
        )
