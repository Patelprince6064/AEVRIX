"""Memory Delete Tool for removing stored memories."""
from typing import Any, Dict

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema


class MemoryDeleteTool(BaseTool):
    """Tool allowing safe deletion or deactivation of stored memories."""

    name = "memory_delete"
    description = (
        "Delete or remove a memory by its ID. Deleted memories are deactivated and will no longer appear in search results."
    )
    permission_level = PermissionLevel.SAFE
    category = "memory"

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="memory_id",
                    type="string",
                    description="The unique ID of the memory to delete.",
                    required=True,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        memory_id = arguments.get("memory_id", "").strip()
        if not memory_id:
            return ToolResult.fail(tool_name=self.name, code="INVALID_ID", message="Memory ID is required.")

        user_id = context.user_id or "default_user"

        if context.memory_service:
            try:
                deleted = await context.memory_service.delete_memory(memory_id, user_id=user_id)
                if not deleted:
                    return ToolResult.fail(tool_name=self.name, code="NOT_FOUND", message=f"Memory '{memory_id}' not found.")
                return ToolResult.ok(tool_name=self.name, output={"status": "deleted", "memory_id": memory_id})
            except Exception as e:
                return ToolResult.fail(tool_name=self.name, code="DELETE_ERROR", message=str(e))

        elif context.memory_manager:
            try:
                deleted = await context.memory_manager.store.delete(memory_id, user_id=user_id)
                if not deleted:
                    return ToolResult.fail(tool_name=self.name, code="NOT_FOUND", message="Memory not found.")
                await context.memory_manager.vector_store.delete([memory_id])
                return ToolResult.ok(tool_name=self.name, output={"status": "deleted", "memory_id": memory_id})
            except Exception as e:
                return ToolResult.fail(tool_name=self.name, code="DELETE_ERROR", message=str(e))

        return ToolResult.fail(tool_name=self.name, code="NO_MEMORY_SERVICE", message="Memory service unavailable.")
