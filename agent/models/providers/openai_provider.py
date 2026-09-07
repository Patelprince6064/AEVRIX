"""OpenAI LLM Provider Implementation with Tool Calling support."""
import json
from typing import Any, AsyncIterator, Dict, List, Optional

from agent.core.message import Message, Role, ToolCall
from agent.models.base import (
    LLMAuthenticationError,
    LLMConnectionError,
    LLMProvider,
    LLMProviderError,
    LLMResponse,
    LLMStreamChunk,
    ResponseType,
)
from agent.tools.schema import ToolSchema

try:
    from openai import APIConnectionError, AuthenticationError, AsyncOpenAI
except ImportError:
    AsyncOpenAI = None
    AuthenticationError = Exception
    APIConnectionError = Exception


class OpenAIProvider(LLMProvider):
    """OpenAI API provider with tool calling for AEVRIX Agent."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        base_url: str | None = None,
        timeout: float = 60.0,
        **kwargs,
    ):
        super().__init__(model=model, **kwargs)
        if not api_key:
            raise LLMAuthenticationError("OpenAI API key is required.")

        if AsyncOpenAI is None:
            raise LLMProviderError("openai package is not installed. Please install 'openai'.")

        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
        )

    @staticmethod
    def _reconstruct_tool_name(chunks: list[str]) -> str:
        """Reconstruct tool name from streaming chunks, handling duplicates and partials."""
        if not chunks:
            return ""
        if len(chunks) == 1:
            return chunks[0]

        # Find the longest chunk (most complete name)
        longest = max(chunks, key=len)

        # If any chunk equals the longest, the API sent the full name repeatedly
        if chunks.count(longest) > 1:
            return longest

        # Try building by concatenation
        result = ""
        for chunk in chunks:
            if not result:
                result = chunk
            elif chunk.startswith(result):
                result = chunk
            elif not result.endswith(chunk):
                result += chunk

        return result

    def _format_messages(self, messages: List[Message]) -> List[dict]:
        """Convert internal Message representations to OpenAI API message dicts."""
        formatted = []
        for msg in messages:
            role = msg.role.value if isinstance(msg.role, Role) else str(msg.role)
            item: Dict[str, Any] = {"role": role, "content": msg.content or ""}

            if msg.tool_calls:
                item["tool_calls"] = [
                    {
                        "id": tc["id"] if isinstance(tc, dict) else tc.id,
                        "type": "function",
                        "function": {
                            "name": tc["name"] if isinstance(tc, dict) else tc.name,
                            "arguments": json.dumps(tc["arguments"]) if isinstance(tc.get("arguments") if isinstance(tc, dict) else tc.arguments, dict) else (tc["arguments"] if isinstance(tc, dict) else tc.arguments),
                        },
                    }
                    for tc in msg.tool_calls
                ]

            if role == "tool" and msg.tool_call_id:
                item["tool_call_id"] = msg.tool_call_id

            formatted.append(item)
        return formatted

    def _format_tools(self, tools: Optional[List[ToolSchema]]) -> Optional[List[dict]]:
        """Format tool schemas for OpenAI API."""
        if not tools:
            return None
        return [tool.to_openai_tool() for tool in tools]

    async def generate(
        self,
        messages: List[Message],
        tools: Optional[List[ToolSchema]] = None,
    ) -> LLMResponse:
        """Generate a response, detecting tool calls if requested."""
        if not messages:
            raise LLMProviderError("Cannot generate response for empty message list.")

        try:
            formatted_messages = self._format_messages(messages)
            openai_tools = self._format_tools(tools)

            kwargs: Dict[str, Any] = {
                "model": self.model,
                "messages": formatted_messages,
                "stream": False,
            }
            if openai_tools:
                kwargs["tools"] = openai_tools
                kwargs["tool_choice"] = "auto"

            response = await self.client.chat.completions.create(**kwargs)
            choice = response.choices[0]
            message = choice.message

            # Check if model requested tool calls
            if message.tool_calls:
                parsed_calls: List[ToolCall] = []
                for tc in message.tool_calls:
                    try:
                        args = json.loads(tc.function.arguments) if tc.function.arguments else {}
                    except Exception:
                        args = {"raw": tc.function.arguments}

                    parsed_calls.append(
                        ToolCall(
                            id=tc.id,
                            name=tc.function.name,
                            arguments=args,
                        )
                    )
                return LLMResponse(
                    type=ResponseType.TOOL_CALL,
                    content=message.content or "",
                    tool_calls=parsed_calls,
                    raw_response=response,
                )

            return LLMResponse(
                type=ResponseType.FINAL_RESPONSE,
                content=message.content or "",
                raw_response=response,
            )
        except AuthenticationError as e:
            raise LLMAuthenticationError(str(e), original_error=e)
        except APIConnectionError as e:
            raise LLMConnectionError(str(e), original_error=e)
        except Exception as e:
            raise LLMProviderError(f"OpenAI generation error: {str(e)}", original_error=e)

    async def stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolSchema]] = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        """Stream response chunks or tool calls."""
        if not messages:
            raise LLMProviderError("Cannot stream response for empty message list.")

        try:
            formatted_messages = self._format_messages(messages)
            openai_tools = self._format_tools(tools)

            kwargs: Dict[str, Any] = {
                "model": self.model,
                "messages": formatted_messages,
                "stream": True,
            }
            if openai_tools:
                kwargs["tools"] = openai_tools
                kwargs["tool_choice"] = "auto"

            response_stream = await self.client.chat.completions.create(**kwargs)

            accumulated_tool_calls: Dict[int, Dict[str, Any]] = {}

            async for chunk in response_stream:
                if not chunk.choices or len(chunk.choices) == 0:
                    continue

                delta = chunk.choices[0].delta

                # If text delta
                if delta and delta.content:
                    yield LLMStreamChunk(type="delta", content=delta.content)

                # If tool calls delta
                if delta and delta.tool_calls:
                    for tc_chunk in delta.tool_calls:
                        idx = tc_chunk.index
                        if idx not in accumulated_tool_calls:
                            accumulated_tool_calls[idx] = {
                                "id": tc_chunk.id or f"call_{idx}",
                                "name": "",
                                "name_chunks": [],
                                "arguments_str": "",
                            }
                        if tc_chunk.id:
                            accumulated_tool_calls[idx]["id"] = tc_chunk.id
                        if tc_chunk.function and tc_chunk.function.name:
                            accumulated_tool_calls[idx]["name_chunks"].append(tc_chunk.function.name)
                        if tc_chunk.function and tc_chunk.function.arguments:
                            accumulated_tool_calls[idx]["arguments_str"] += tc_chunk.function.arguments

            # Reconstruct tool call names from accumulated chunks
            if accumulated_tool_calls:
                for idx, tc_data in accumulated_tool_calls.items():
                    tc_data["name"] = self._reconstruct_tool_name(tc_data["name_chunks"])

            # If tool calls were accumulated, emit them
            if accumulated_tool_calls:
                for idx, tc_data in accumulated_tool_calls.items():
                    try:
                        args = json.loads(tc_data["arguments_str"]) if tc_data["arguments_str"] else {}
                    except Exception:
                        args = {"raw": tc_data["arguments_str"]}

                    yield LLMStreamChunk(
                        type="tool_call",
                        tool_call=ToolCall(
                            id=tc_data["id"],
                            name=tc_data["name"],
                            arguments=args,
                        ),
                    )

        except AuthenticationError as e:
            raise LLMAuthenticationError(str(e), original_error=e)
        except APIConnectionError as e:
            raise LLMConnectionError(str(e), original_error=e)
        except Exception as e:
            raise LLMProviderError(f"OpenAI streaming error: {str(e)}", original_error=e)
        finally:
            if "response_stream" in locals() and hasattr(response_stream, "close"):
                try:
                    await response_stream.close()
                except Exception:
                    pass
