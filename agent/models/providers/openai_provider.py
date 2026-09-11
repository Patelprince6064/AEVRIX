"""OpenAI LLM Provider Implementation with Tool Calling support."""
import asyncio
import json
import logging
import random
from typing import Any, AsyncIterator, Dict, List, Optional

from agent.core.message import Message, Role, ToolCall
from agent.models.base import (
    LLMAuthenticationError,
    LLMConnectionError,
    LLMProvider,
    LLMProviderError,
    LLMRateLimitError,
    LLMResponse,
    LLMStreamChunk,
    ResponseType,
)
from agent.tools.schema import ToolSchema

logger = logging.getLogger("nova.agent.openai_provider")

try:
    from openai import APIConnectionError, AuthenticationError, AsyncOpenAI
except ImportError:
    AsyncOpenAI = None
    AuthenticationError = Exception
    APIConnectionError = Exception


class OpenAIProvider(LLMProvider):
    """OpenAI API provider with tool calling for AEVRIX Agent."""

    # Retry configuration for 429 errors
    MAX_RETRIES = 3
    BASE_BACKOFF = 1.0
    MAX_BACKOFF = 30.0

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

    def _classify_http_error(self, status_code: int, error_body: str) -> LLMProviderError:
        """Classify HTTP errors into specific LLM error types."""
        if status_code == 401:
            return LLMAuthenticationError("Invalid API key or authentication failed.")
        elif status_code == 403:
            return LLMProviderError(f"Access denied by provider: {error_body[:200]}", code="LLM_ACCESS_DENIED")
        elif status_code == 429:
            return LLMRateLimitError(
                "AI provider rate limit reached. Please wait and try again.",
                retry_after=self._parse_retry_after(error_body),
            )
        elif status_code == 408:
            return LLMConnectionError("Request to AI provider timed out.")
        elif status_code >= 500:
            return LLMProviderError(f"AI provider server error ({status_code}): {error_body[:200]}", code="LLM_SERVER_ERROR")
        else:
            return LLMProviderError(f"AI provider error ({status_code}): {error_body[:200]}")

    @staticmethod
    def _parse_retry_after(error_body: str) -> float | None:
        """Try to extract Retry-After value from error body."""
        try:
            data = json.loads(error_body) if error_body else {}
            return data.get("retry_after") or data.get("retry-after")
        except Exception:
            return None

    async def _retry_with_backoff(self, operation, *args, **kwargs):
        """Execute operation with exponential backoff on 429 errors."""
        last_error = None
        for attempt in range(self.MAX_RETRIES):
            try:
                return await operation(*args, **kwargs)
            except Exception as e:
                last_error = e
                if not self._is_rate_limit_error(e):
                    raise

                retry_after = self._extract_retry_after(e)
                if attempt < self.MAX_RETRIES - 1:
                    backoff = retry_after or min(
                        self.BASE_BACKOFF * (2 ** attempt) + random.uniform(0, 0.5),
                        self.MAX_BACKOFF,
                    )
                    logger.warning(
                        "Rate limit hit (attempt %d/%d), retrying in %.1fs...",
                        attempt + 1, self.MAX_RETRIES, backoff,
                    )
                    await asyncio.sleep(backoff)

        raise last_error

    @staticmethod
    def _is_rate_limit_error(error: Exception) -> bool:
        """Check if an error is a rate limit error."""
        if isinstance(error, LLMRateLimitError):
            return True
        error_str = str(error).lower()
        return "429" in error_str or "rate" in error_str or "rate_limit" in error_str

    @staticmethod
    def _extract_retry_after(error: Exception) -> float | None:
        """Extract retry_after from error if available."""
        if isinstance(error, LLMRateLimitError):
            return error.retry_after
        return None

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

        async def _do_generate():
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

        try:
            return await self._retry_with_backoff(_do_generate)
        except AuthenticationError as e:
            raise LLMAuthenticationError(str(e), original_error=e)
        except APIConnectionError as e:
            raise LLMConnectionError(str(e), original_error=e)
        except LLMProviderError:
            raise
        except Exception as e:
            error_str = str(e)
            if "429" in error_str or "rate" in error_str.lower():
                raise LLMRateLimitError(
                    "AI provider rate limit reached. Please wait and try again.",
                    original_error=e,
                )
            raise LLMProviderError(f"OpenAI generation error: {error_str}", original_error=e)

    async def _stream_with_retry(
        self,
        formatted_messages: List[dict],
        openai_tools: Optional[List[dict]],
    ) -> AsyncIterator[LLMStreamChunk]:
        """Internal streaming generator with retry on 429 for initial connection."""
        last_error = None
        for attempt in range(self.MAX_RETRIES):
            response_stream = None
            try:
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

                    if delta and delta.content:
                        yield LLMStreamChunk(type="delta", content=delta.content)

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

                if accumulated_tool_calls:
                    for idx, tc_data in accumulated_tool_calls.items():
                        tc_data["name"] = self._reconstruct_tool_name(tc_data["name_chunks"])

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
                return

            except AuthenticationError as e:
                raise LLMAuthenticationError(str(e), original_error=e)
            except APIConnectionError as e:
                raise LLMConnectionError(str(e), original_error=e)
            except LLMProviderError:
                raise
            except Exception as e:
                last_error = e
                if not self._is_rate_limit_error(e):
                    error_str = str(e)
                    if "401" in error_str or "auth" in error_str.lower():
                        raise LLMAuthenticationError(str(e), original_error=e)
                    raise LLMProviderError(f"OpenAI streaming error: {error_str}", original_error=e)

                if attempt < self.MAX_RETRIES - 1:
                    retry_after = self._extract_retry_after(e)
                    backoff = retry_after or min(
                        self.BASE_BACKOFF * (2 ** attempt) + random.uniform(0, 0.5),
                        self.MAX_BACKOFF,
                    )
                    logger.warning(
                        "Stream rate limit hit (attempt %d/%d), retrying in %.1fs...",
                        attempt + 1, self.MAX_RETRIES, backoff,
                    )
                    await asyncio.sleep(backoff)
            finally:
                if response_stream is not None and hasattr(response_stream, "close"):
                    try:
                        await response_stream.close()
                    except Exception:
                        pass

        raise last_error

    async def stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolSchema]] = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        """Stream response chunks or tool calls with retry on 429."""
        if not messages:
            raise LLMProviderError("Cannot stream response for empty message list.")

        formatted_messages = self._format_messages(messages)
        openai_tools = self._format_tools(tools)

        async for chunk in self._stream_with_retry(formatted_messages, openai_tools):
            yield chunk
