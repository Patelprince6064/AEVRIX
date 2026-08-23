"""Memory Create Tool for explicitly saving facts, preferences, or project decisions."""
from typing import Any, Dict

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema


class MemoryCreateTool(BaseTool):
    """Tool allowing explicit creation and storage of long-term memories."""

    name = "memory_create"
    description = (
        "Create a persistent memory for an important fact, user preference, project architectural decision, or guideline. "
        "Will be securely validated and made available across future conversations."
    )
    permission_level = PermissionLevel.SAFE
    category = "memory"

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="content",
                    type="string",
                    description="The fact, preference, or information to remember permanently.",
                    required=True,
                ),
                ParameterProperty(
                    name="memory_type",
                    type="string",
                    description="Memory category: 'project', 'preference', 'semantic', or 'episodic'. Default is 'semantic'.",
                    required=False,
                    default="semantic",
                ),
                ParameterProperty(
                    name="importance",
                    type="number",
                    description="Importance score from 0.0 (low) to 1.0 (vital). Default is 0.8.",
                    required=False,
                    default=0.8,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        content = arguments.get("content", "").strip()
        if not content:
            return ToolResult.fail(tool_name=self.name, code="EMPTY_CONTENT", message="Memory content cannot be empty.")

        memory_type = arguments.get("memory_type", "semantic")
        importance = float(arguments.get("importance", 0.8))
        user_id = context.user_id or "default_user"
        project_id = context.project_id

        if context.memory_service:
            try:
                mem = await context.memory_service.create_memory(
                    content=content,
                    user_id=user_id,
                    memory_type=memory_type,
                    project_id=project_id,
                    conversation_id=context.conversation_id,
                    importance=importance,
                    confidence=1.0,
                    source_type="user_explicit",
                )
                if not mem:
                    return ToolResult.fail(
                        tool_name=self.name,
                        code="POLICY_REJECTED",
                        message="Memory rejected by security or privacy policies (e.g. contains secrets or disabled).",
                    )
                return ToolResult.ok(
                    tool_name=self.name,
                    output={"status": "created", "memory_id": mem.id, "content": mem.content, "type": mem.memory_type},
                )
            except Exception as e:
                return ToolResult.fail(tool_name=self.name, code="CREATION_ERROR", message=str(e))

        elif context.memory_manager:
            from agent.memory.types import MemorySourceType, MemoryType
            mt_enum = MemoryType(memory_type) if memory_type in [e.value for e in MemoryType] else MemoryType.SEMANTIC
            mem_id = await context.memory_manager.memorize(
                content=content,
                memory_type=mt_enum,
                user_id=user_id,
                project_id=project_id,
                conversation_id=context.conversation_id,
                importance=importance,
                confidence=1.0,
                source_type=MemorySourceType.USER_EXPLICIT,
            )
            if not mem_id:
                return ToolResult.fail(tool_name=self.name, code="POLICY_REJECTED", message="Memory rejected by security policy.")
            return ToolResult.ok(
                tool_name=self.name,
                output={"status": "created", "memory_id": mem_id, "content": content, "type": memory_type},
            )

        return ToolResult.ok(
            tool_name=self.name,
            output={"status": "acknowledged", "content": content, "note": "Memory noted for current session."},
        )
