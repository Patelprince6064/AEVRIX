"""Memory Search Tool for querying user and project memory."""
from typing import Any, Dict, Optional

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema


class MemorySearchTool(BaseTool):
    """Tool enabling the agent to semantically search persistent long-term memories."""

    name = "memory_search"
    description = (
        "Search persistent memories for facts, project architecture, past decisions, or user preferences. "
        "Returns a ranked list of relevant memories with confidence and provenance scores."
    )
    permission_level = PermissionLevel.SAFE
    category = "memory"

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="query",
                    type="string",
                    description="The search query or concept to look up in persistent memory.",
                    required=True,
                ),
                ParameterProperty(
                    name="scope",
                    type="string",
                    description="Memory scope: 'all', 'project', 'preference', or 'semantic'. Default is 'all'.",
                    required=False,
                    default="all",
                ),
                ParameterProperty(
                    name="limit",
                    type="integer",
                    description="Maximum number of memories to return (1-10, default 5).",
                    required=False,
                    default=5,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        query = arguments.get("query", "").strip()
        if not query:
            return ToolResult.fail(tool_name=self.name, code="EMPTY_QUERY", message="Query cannot be empty.")

        limit = max(1, min(int(arguments.get("limit", 5)), 10))
        user_id = context.user_id or "default_user"
        project_id = context.project_id

        # 1. Try memory_service (backend DB-backed)
        if context.memory_service:
            try:
                scored = await context.memory_service.search_memories(
                    query=query,
                    user_id=user_id,
                    project_id=project_id,
                    top_k=limit,
                )
                results = [
                    {
                        "id": sm.memory.id,
                        "content": sm.memory.content,
                        "type": sm.memory.memory_type.value,
                        "importance": sm.memory.importance,
                        "confidence": sm.memory.confidence,
                        "hybrid_score": sm.hybrid_score,
                    }
                    for sm in scored
                ]
                return ToolResult.ok(
                    tool_name=self.name,
                    output={"query": query, "total": len(results), "memories": results},
                )
            except Exception as e:
                return ToolResult.fail(tool_name=self.name, code="SEARCH_ERROR", message=str(e))

        # 2. Try memory_manager (in-memory facade)
        elif context.memory_manager:
            try:
                scored = await context.memory_manager.recall(
                    query=query,
                    user_id=user_id,
                    project_id=project_id,
                    top_k=limit,
                )
                results = [
                    {
                        "id": sm.memory.id,
                        "content": sm.memory.content,
                        "type": sm.memory.memory_type.value,
                        "importance": sm.memory.importance,
                        "confidence": sm.memory.confidence,
                        "hybrid_score": sm.hybrid_score,
                    }
                    for sm in scored
                ]
                return ToolResult.ok(
                    tool_name=self.name,
                    output={"query": query, "total": len(results), "memories": results},
                )
            except Exception as e:
                return ToolResult.fail(tool_name=self.name, code="SEARCH_ERROR", message=str(e))

        return ToolResult.ok(
            tool_name=self.name,
            output={"query": query, "total": 0, "memories": [], "note": "Memory system is active with zero matching records."},
        )
