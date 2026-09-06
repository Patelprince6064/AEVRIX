"""Document Search Tool for RAG-based knowledge retrieval from uploaded documents."""
from typing import Any, Dict, Optional

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema


class DocumentSearchTool(BaseTool):
    """Tool enabling the agent to semantically search uploaded user documents for RAG-augmented answers."""

    name = "document_search"
    description = (
        "Search through the user's uploaded documents (PDF, DOCX, TXT, CSV, XLSX) "
        "to find relevant content for answering questions. Returns matching text chunks "
        "with source file names and page numbers for citation."
    )
    permission_level = PermissionLevel.SAFE
    category = "documents"

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="query",
                    type="string",
                    description="The search query or question to find relevant content in uploaded documents.",
                    required=True,
                ),
                ParameterProperty(
                    name="top_k",
                    type="integer",
                    description="Maximum number of relevant chunks to return (1-10, default 5).",
                    required=False,
                    default=5,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        query = arguments.get("query", "").strip()
        if not query:
            return ToolResult.fail(tool_name=self.name, code="EMPTY_QUERY", message="Query cannot be empty.")

        top_k = max(1, min(int(arguments.get("top_k", 5)), 10))
        user_id = context.user_id or "default_user"

        if not context.memory_service:
            return ToolResult.ok(
                tool_name=self.name,
                output={"query": query, "total": 0, "chunks": [], "note": "Document knowledge system is not available."},
            )

        try:
            chunks = await context.memory_service.retrieve_document_context(
                user_id=user_id,
                query=query,
                top_k=top_k,
            )

            results = []
            for chunk in chunks:
                results.append({
                    "chunk_id": chunk.chunk_id,
                    "filename": chunk.filename,
                    "page_number": chunk.page_number,
                    "chunk_index": chunk.chunk_index,
                    "content": chunk.content,
                    "similarity_score": chunk.similarity_score,
                    "citation": chunk.to_citation(),
                })

            return ToolResult.ok(
                tool_name=self.name,
                output={
                    "query": query,
                    "total": len(results),
                    "chunks": results,
                },
            )
        except Exception as e:
            return ToolResult.fail(tool_name=self.name, code="SEARCH_ERROR", message=str(e))
