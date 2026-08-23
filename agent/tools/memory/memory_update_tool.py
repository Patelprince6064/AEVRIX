"""Memory Update Tool for updating existing memory entries."""
from typing import Any, Dict

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema


class MemoryUpdateTool(BaseTool):
    """Tool allowing modification or updating of stored memories."""

    name = "memory_update"
    description = "Update the content, importance, or summary of an existing memory."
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
                    description="The unique ID of the memory to update.",
                    required=True,
                ),
                ParameterProperty(
                    name="content",
                    type="string",
                    description="New updated content for the memory.",
                    required=True,
                ),
                ParameterProperty(
                    name="importance",
                    type="number",
                    description="Updated importance score (0.0 to 1.0).",
                    required=False,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        memory_id = arguments.get("memory_id", "").strip()
        new_content = arguments.get("content", "").strip()
        if not memory_id or not new_content:
            return ToolResult.fail(
                tool_name=self.name,
                code="INVALID_ARGUMENTS",
                message="Both 'memory_id' and 'content' parameters are required.",
            )

        user_id = context.user_id or "default_user"
        fields = {"content": new_content}
        if "importance" in arguments:
            fields["importance"] = float(arguments["importance"])

        if context.memory_service:
            try:
                updated = await context.memory_service.update_memory(memory_id, user_id=user_id, **fields)
                if not updated:
                    return ToolResult.fail(
                        tool_name=self.name,
                        code="NOT_FOUND",
                        message=f"Memory '{memory_id}' not found or access denied.",
                    )
                return ToolResult.ok(
                    tool_name=self.name,
                    output={"status": "updated", "memory_id": updated.id, "content": updated.content},
                )
            except Exception as e:
                return ToolResult.fail(tool_name=self.name, code="UPDATE_ERROR", message=str(e))

        elif context.memory_manager:
            try:
                updated_entry = await context.memory_manager.store.update(memory_id, user_id=user_id, **fields)
                if not updated_entry:
                    return ToolResult.fail(tool_name=self.name, code="NOT_FOUND", message="Memory not found.")
                return ToolResult.ok(
                    tool_name=self.name,
                    output={"status": "updated", "memory_id": memory_id, "content": new_content},
                )
            except Exception as e:
                return ToolResult.fail(tool_name=self.name, code="UPDATE_ERROR", message=str(e))

        return ToolResult.fail(tool_name=self.name, code="NO_MEMORY_SERVICE", message="Memory service unavailable.")
