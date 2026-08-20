"""Agent Executor for dispatching normalized actions and producing standardized observations."""
import logging
from typing import Any, Dict, Optional

from agent.core.action import Action, ActionType
from agent.core.context import AgentContext
from agent.core.observation import Observation, ObservationType
from agent.tools.context import ToolContext
from agent.tools.result import ToolResult

logger = logging.getLogger("nova.agent.executor")


class AgentExecutor:
    """Dispatches normalized Actions to execution engines and produces standard Observations."""

    async def execute_action(
        self,
        action: Action,
        step_number: int,
        context: AgentContext,
    ) -> Observation:
        """Execute a normalized action safely and return an Observation."""
        action.validate()

        if action.type == ActionType.TOOL_CALL:
            tool_name = action.tool_name or "unknown"
            args = action.arguments

            # Check if tool is registered
            if not context.registry.has(tool_name):
                logger.warning(f"Attempted to call unregistered tool '{tool_name}'")
                return Observation(
                    step_number=step_number,
                    type=ObservationType.ERROR,
                    tool_name=tool_name,
                    success=False,
                    error=f"Tool '{tool_name}' is not registered or unavailable.",
                )

            tool_ctx = ToolContext(
                conversation_id=context.conversation_id or context.task.conversation_id,
                message_id=context.task.id,
            )

            try:
                result: ToolResult = await context.executor.execute(
                    tool_name=tool_name,
                    arguments=args,
                    context=tool_ctx,
                )

                if result.success:
                    return Observation(
                        step_number=step_number,
                        type=ObservationType.TOOL_RESULT,
                        tool_name=tool_name,
                        success=True,
                        output=result.output,
                        metadata=result.metadata,
                    )
                else:
                    err_msg = result.error.message if result.error else "Unknown tool execution failure"
                    return Observation(
                        step_number=step_number,
                        type=ObservationType.TOOL_RESULT,
                        tool_name=tool_name,
                        success=False,
                        error=err_msg,
                        metadata=result.metadata,
                    )

            except Exception as e:
                logger.exception(f"Unexpected exception executing tool '{tool_name}': {str(e)}")
                return Observation(
                    step_number=step_number,
                    type=ObservationType.ERROR,
                    tool_name=tool_name,
                    success=False,
                    error=f"Exception during tool execution: {str(e)}",
                )

        elif action.type == ActionType.FINAL_RESPONSE:
            return Observation(
                step_number=step_number,
                type=ObservationType.FINAL_ANSWER,
                success=True,
                output=action.content or "",
            )

        elif action.type == ActionType.REPLAN:
            return Observation(
                step_number=step_number,
                type=ObservationType.REPLAN,
                success=True,
                output="Replanning requested.",
                metadata={"reason": action.reason},
            )

        elif action.type == ActionType.WAIT_FOR_USER:
            return Observation(
                step_number=step_number,
                type=ObservationType.SYSTEM_EVENT,
                success=True,
                output="Waiting for user input or approval.",
            )

        else:
            return Observation(
                step_number=step_number,
                type=ObservationType.ERROR,
                success=False,
                error=f"Unknown action type: {action.type}",
            )
