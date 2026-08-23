"""Memory List Tool for browsing stored memories."""
from typing import Any, Dict

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema


class MemoryListTool(BaseTool):
    """Tool allowing the agent to list and inspect stored memories."""

    name = "memory_list"
    description = "List stored memories filtered by category (preference, project, semantic, episodic)."
    permission_level = PermissionLevel.SAFE
    category = "memory"

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="memory_type",
                    type="string",
                    description="Category filter: 'preference', 'project', 'semantic', 'episodic', or 'all'. Default is 'all'.",
                    required=False,
                    default="all",
                ),
                ParameterProperty(
                    name="limit",
                    type="integer",
                    description="Maximum number of memories to return (1-20, default 10).",
                    required=False,
                    default=10,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        mem_type_raw = arguments.get("memory_type", "all").strip().lower()
        mem_type = None if mem_type_raw in ("all", "") else mem_type_raw
        limit = max(1, min(int(arguments.get("limit", 10)), 20))
        user_id = context.user_id or "default_user"

        if context.memory_service:
            try:
                memories = await context.memory_service.list_memories(
                    user_id=user_id,
                    project_id=context.project_id,
                    memory_type=mem_type,
                    limit=limit,
                )
                items = [
                    {
                        "id": m.id,
                        "content": m.content,
                        "type": m.memory_type,
                        "importance": m.importance,
                        "created_at": m.created_at.isoformat(),
                    }
                    for m in memories
                ]
                return ToolResult.ok(tool_name=self.name, output={"total": len(items), "memories": items})
            except Exception as e:
                return ToolResult.fail(tool_name=self.name, code="LIST_ERROR", message=str(e))

        elif context.memory_manager:
            from agent.memory.types import MemoryType
            mt_enum = MemoryType(mem_type) if mem_type and mem_type in [e.value for e in MemoryType] else None
            memories = await context.memory_manager.store.list(
                user_id=user_id,
                project_id=context.project_id,
                memory_type=mt_enum,
                limit=limit,
            )
            items = [
                {
                    "id": m.id,
                    "content": m.content,
                    "type": m.memory_type.value,
                    "importance": m.importance,
                    "created_at": m.created_at.isoformat(),
                }
                for m in memories
            ]
            return ToolResult.ok(tool_name=self.name, output={"total": len(items), "memories": items})

        return ToolResult.ok(tool_name=self.name, output={"total": 0, "memories": []})
