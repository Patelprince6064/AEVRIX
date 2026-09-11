"""Action Selector determining the next normalized action from state, plan, and LLM reasoning."""
import json
import logging
from typing import Any, Dict, List, Optional

from agent.core.action import Action, ActionType
from agent.core.context import AgentContext
from agent.core.observation import Observation
from agent.core.planner import Plan, StepStatus
from agent.core.prompt_builder import PromptBuilder
from agent.core.state import AgentState
from agent.models.base import (
    LLMAuthenticationError,
    LLMConnectionError,
    LLMProviderError,
    LLMRateLimitError,
    ResponseType,
)
from agent.tools.schema import ToolSchema

logger = logging.getLogger("nova.agent.action_selector")


class ActionSelector:
    """Selects the next discrete action based on current agent state, plan, observations, and LLM reasoning."""

    def __init__(self, prompt_builder: Optional[PromptBuilder] = None):
        self.prompt_builder = prompt_builder or PromptBuilder()

    async def select_action(
        self,
        state: AgentState,
        context: AgentContext,
        tools: Optional[List[ToolSchema]] = None,
        conversation_history: Optional[List[Any]] = None,
        memory_context: str = "",
        document_context: str = "",
    ) -> Action:
        """Query LLM provider with structured context to determine next normalized Action."""
        schemas = tools if tools is not None else context.registry.get_schemas()

        # Build structured messages
        messages = self.prompt_builder.build_context_messages(
            state=state,
            conversation_history=conversation_history,
            tools=schemas,
            memory_context=memory_context,
            document_context=document_context,
        )


        try:
            response = await context.provider.generate(
                messages=messages,
                tools=schemas if schemas else None,
            )

            # Case 1: Model returned a tool call
            if response.type == ResponseType.TOOL_CALL and response.tool_calls:
                tc = response.tool_calls[0]
                action = Action(
                    type=ActionType.TOOL_CALL,
                    tool_name=tc.name,
                    arguments=tc.arguments if isinstance(tc.arguments, dict) else {},
                    reason=f"Invoking tool '{tc.name}'",
                )
                action.validate()
                return action

            # Case 2: Model returned a final text response
            content = response.content or ""

            # Check if content has structured JSON indicating an action
            action = self._try_parse_structured_action(content, schemas)
            if action:
                return action

            # Otherwise, it's a direct FINAL_RESPONSE
            return Action(
                type=ActionType.FINAL_RESPONSE,
                content=content,
            )

        except LLMRateLimitError as e:
            logger.warning(f"ActionSelector rate limit: {e}")
            error_msg = "AI provider rate limit reached. Please wait and try again shortly."
            if state.consecutive_retries >= context.config.max_retries_per_action:
                return Action(type=ActionType.FINAL_RESPONSE, content=error_msg)
            return Action(type=ActionType.REPLAN, reason=f"Rate limit: {e}")
        except LLMAuthenticationError as e:
            logger.error(f"ActionSelector auth error: {e}")
            error_msg = "Authentication failed. Please check your API key configuration."
            return Action(type=ActionType.FINAL_RESPONSE, content=error_msg)
        except LLMConnectionError as e:
            logger.error(f"ActionSelector connection error: {e}")
            error_msg = "Unable to connect to AI provider. Please check your network and provider status."
            if state.consecutive_retries >= context.config.max_retries_per_action:
                return Action(type=ActionType.FINAL_RESPONSE, content=error_msg)
            return Action(type=ActionType.REPLAN, reason=f"Connection error: {e}")
        except LLMProviderError as e:
            logger.error(f"ActionSelector provider error: {e}")
            error_msg = f"AI provider error: {e.message[:200]}"
            if state.consecutive_retries >= context.config.max_retries_per_action:
                return Action(type=ActionType.FINAL_RESPONSE, content=error_msg)
            return Action(type=ActionType.REPLAN, reason=f"Provider error: {e}")
        except Exception as e:
            logger.error(f"ActionSelector error: {str(e)}")
            error_str = str(e).lower()
            if "429" in error_str or "rate" in error_str or "rate_limit" in error_str:
                error_msg = "AI provider rate limit reached. Please wait and try again shortly."
            elif "401" in error_str or "auth" in error_str or "api key" in error_str:
                error_msg = "Authentication failed. Please check your API key configuration."
            elif "connection" in error_str or "connect" in error_str:
                error_msg = "Unable to connect to AI provider. Please check your network and provider status."
            else:
                error_msg = f"AI provider error: {str(e)[:200]}"
            if state.consecutive_retries >= context.config.max_retries_per_action:
                return Action(type=ActionType.FINAL_RESPONSE, content=error_msg)
            return Action(type=ActionType.REPLAN, reason=f"Action selection failed: {str(e)}")

    async def select_action_stream(
        self,
        state: AgentState,
        context: AgentContext,
        tools: Optional[List[ToolSchema]] = None,
        conversation_history: Optional[List[Any]] = None,
        memory_context: str = "",
        document_context: str = "",
    ):
        """Stream action generation, yielding text chunks as they arrive from the LLM."""
        schemas = tools if tools is not None else context.registry.get_schemas()
        messages = self.prompt_builder.build_context_messages(
            state=state,
            conversation_history=conversation_history,
            tools=schemas,
            memory_context=memory_context,
            document_context=document_context,
        )

        try:
            accumulated_text = []
            tool_calls = []

            async for stream_chunk in context.provider.stream(
                messages=messages,
                tools=schemas if schemas else None,
            ):
                if stream_chunk.type == "delta" and stream_chunk.content:
                    accumulated_text.append(stream_chunk.content)
                    yield ("chunk", stream_chunk.content, None)
                elif stream_chunk.type == "tool_call" and stream_chunk.tool_call:
                    tool_calls.append(stream_chunk.tool_call)

            full_content = "".join(accumulated_text)

            if tool_calls:
                tc = tool_calls[0]
                action = Action(
                    type=ActionType.TOOL_CALL,
                    tool_name=tc.name,
                    arguments=tc.arguments if isinstance(tc.arguments, dict) else {},
                    reason=f"Invoking tool '{tc.name}'",
                )
                yield ("action", None, action)
                return

            structured = self._try_parse_structured_action(full_content, schemas)
            if structured:
                yield ("action", None, structured)
                return

            yield ("action", None, Action(type=ActionType.FINAL_RESPONSE, content=full_content))

        except LLMRateLimitError as e:
            logger.warning(f"Streaming action selection rate limit: {e}")
            error_msg = "AI provider rate limit reached. Please wait and try again shortly."
            yield ("action", None, Action(type=ActionType.REPLAN, reason=f"Rate limit: {e}"))
        except LLMAuthenticationError as e:
            logger.error(f"Streaming action selection auth error: {e}")
            error_msg = "Authentication failed. Please check your API key configuration."
            yield ("action", None, Action(type=ActionType.FINAL_RESPONSE, content=error_msg))
        except LLMConnectionError as e:
            logger.error(f"Streaming action selection connection error: {e}")
            error_msg = "Unable to connect to AI provider. Please check your network and provider status."
            yield ("action", None, Action(type=ActionType.REPLAN, reason=f"Connection error: {e}"))
        except LLMProviderError as e:
            logger.error(f"Streaming action selection provider error: {e}")
            error_msg = f"AI provider error: {e.message[:200]}"
            yield ("action", None, Action(type=ActionType.REPLAN, reason=f"Provider error: {e}"))
        except Exception as e:
            logger.error(f"Streaming action selection failed, falling back to batch: {e}")
            try:
                fallback_action = await self.select_action(
                    state=state,
                    context=context,
                    tools=tools,
                    conversation_history=conversation_history,
                    memory_context=memory_context,
                    document_context=document_context,
                )
                yield ("action", None, fallback_action)
            except LLMRateLimitError as batch_err:
                logger.warning(f"Batch fallback rate limit: {batch_err}")
                yield ("action", None, Action(
                    type=ActionType.FINAL_RESPONSE,
                    content="AI provider rate limit reached. Please wait and try again shortly.",
                ))
            except LLMAuthenticationError as batch_err:
                logger.error(f"Batch fallback auth error: {batch_err}")
                yield ("action", None, Action(
                    type=ActionType.FINAL_RESPONSE,
                    content="Authentication failed. Please check your API key configuration.",
                ))
            except Exception as batch_err:
                logger.error(f"Batch fallback also failed: {batch_err}")
                yield ("action", None, Action(
                    type=ActionType.FINAL_RESPONSE,
                    content=f"AI provider error: {str(e)[:200]}",
                ))

    def _try_parse_structured_action(
        self, content: str, available_tools: Optional[List[ToolSchema]]
    ) -> Optional[Action]:
        """Try parsing JSON content if model output formatted JSON."""
        content_stripped = content.strip()
        if not (content_stripped.startswith("{") and content_stripped.endswith("}")):
            return None

        try:
            data = json.loads(content_stripped)
            if "action" in data and isinstance(data["action"], dict):
                data = data["action"]

            act_type_str = data.get("type", "").upper()
            if act_type_str == "TOOL_CALL":
                tool_name = data.get("tool_name")
                args = data.get("arguments", {})
                return Action(
                    type=ActionType.TOOL_CALL,
                    tool_name=tool_name,
                    arguments=args if isinstance(args, dict) else {},
                    reason=data.get("reason"),
                )
            elif act_type_str == "FINAL_RESPONSE":
                return Action(
                    type=ActionType.FINAL_RESPONSE,
                    content=data.get("content", ""),
                )
            elif act_type_str == "REPLAN":
                return Action(
                    type=ActionType.REPLAN,
                    reason=data.get("reason", "Replanning requested"),
                )
        except Exception:
            pass
        return None
