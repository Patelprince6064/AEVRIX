"""Abstract base LLM Provider interface."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Optional

from agent.core.message import Message, ToolCall
from agent.tools.schema import ToolSchema


class ResponseType(str, Enum):
    FINAL_RESPONSE = "FINAL_RESPONSE"
    TOOL_CALL = "TOOL_CALL"


@dataclass
class LLMResponse:
    """Normalized response from LLM generation."""
    type: ResponseType
    content: str = ""
    tool_calls: List[ToolCall] = field(default_factory=list)
    raw_response: Optional[Any] = None


@dataclass
class LLMStreamChunk:
    """Normalized stream chunk from LLM provider."""
    type: str  # "delta", "tool_call_start", "tool_call_delta", "done"
    content: Optional[str] = None
    tool_call: Optional[ToolCall] = None


class LLMProviderError(Exception):
    """Base exception for LLM provider errors."""
    def __init__(self, message: str, code: str = "LLM_PROVIDER_ERROR", original_error: Exception | None = None):
        super().__init__(message)
        self.message = message
        self.code = code
        self.original_error = original_error


class LLMAuthenticationError(LLMProviderError):
    """Raised when provider credentials/API key are invalid."""
    def __init__(self, message: str = "Invalid API key or authentication failed", original_error: Exception | None = None):
        super().__init__(message=message, code="LLM_AUTH_ERROR", original_error=original_error)


class LLMConnectionError(LLMProviderError):
    """Raised when connection to provider fails."""
    def __init__(self, message: str = "Failed to connect to LLM provider", original_error: Exception | None = None):
        super().__init__(message=message, code="LLM_CONNECTION_ERROR", original_error=original_error)


class LLMRateLimitError(LLMProviderError):
    """Raised when provider rate limit is hit (HTTP 429)."""
    def __init__(self, message: str = "AI provider rate limit reached", retry_after: float | None = None, original_error: Exception | None = None):
        super().__init__(message=message, code="LLM_RATE_LIMIT_ERROR", original_error=original_error)
        self.retry_after = retry_after


class LLMProvider(ABC):
    """Abstract interface for all LLM providers in AEVRIX Agent."""

    def __init__(self, model: str, **kwargs):
        self.model = model
        self.extra_config = kwargs

    @abstractmethod
    async def generate(
        self,
        messages: List[Message],
        tools: Optional[List[ToolSchema]] = None,
    ) -> LLMResponse:
        """Generate response with optional tool definitions."""
        raise NotImplementedError("Subclasses must implement generate()")

    @abstractmethod
    def stream(
        self,
        messages: List[Message],
        tools: Optional[List[ToolSchema]] = None,
    ) -> AsyncIterator[LLMStreamChunk]:
        """Stream response tokens or tool call requests."""
        raise NotImplementedError("Subclasses must implement stream()")
