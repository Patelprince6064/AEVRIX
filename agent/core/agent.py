"""AEVRIX Agent Core with Autonomous AgentLoop, Planning, and Execution Guards."""
import logging
from typing import Any, AsyncIterator, Dict, List, Optional

from agent.core.context import AgentConfig, AgentContext
from agent.core.events import AgentEvent
from agent.core.loop import AgentLoop
from agent.core.message import Message, Role
from agent.core.planner import Planner
from agent.core.state import AgentState
from agent.core.task import AgentTask
from agent.models.base import LLMProvider
from agent.tools.builtin import create_default_tool_registry
from agent.tools.context import ToolContext
from agent.tools.executor import ToolExecutor
from agent.tools.registry import ToolRegistry

logger = logging.getLogger("nova.agent")

DEFAULT_SYSTEM_PROMPT = (
    "You are AEVRIX, an intelligent, tool-capable AI assistant platform. "
    "You have access to tools for: mathematical calculations, retrieving real-time dates/timezones, and analyzing text. "
    "\n\n"
    "TOOL USE RULES — follow these strictly:\n"
    "1. Only call a tool when the user's request CLEARLY and EXPLICITLY requires it.\n"
    "   - Call 'calculator' ONLY for numeric math expressions (e.g. '12 * 45', 'sqrt(81)').\n"
    "   - Call 'current_time' ONLY when the user asks for the current date, time, or timezone.\n"
    "   - Call text tools ONLY when the user asks for word count, character count, or text statistics.\n"
    "2. NEVER call a tool for conversational messages, greetings, or vague inputs like 'solve this', 'help me', etc.\n"
    "3. If the user's intent is ambiguous or the input is not a valid expression, respond conversationally — do NOT guess or force a tool call.\n"
    "4. Always provide a concise, clear response based on the tool result when a tool is used."
)


class NovaAgent:
    """Central agent orchestrator for AEVRIX Agent with autonomous Agent Loop and Planning."""

    def __init__(
        self,
        provider: LLMProvider,
        registry: Optional[ToolRegistry] = None,
        executor: Optional[ToolExecutor] = None,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
        agent_id: str = "nova-core-01",
        max_tool_calls_per_turn: int = 10,
        max_agent_steps: int = 15,
        max_retries_per_action: int = 2,
        agent_timeout_seconds: float = 120.0,
        tool_timeout_seconds: float = 30.0,
        enable_planning: bool = True,
        enable_replanning: bool = True,
        enable_agent_activity: bool = True,
    ):
        self.provider = provider
        self.registry = registry or create_default_tool_registry()
        self.executor = executor or ToolExecutor(
            self.registry,
            default_timeout_seconds=tool_timeout_seconds,
        )
        self.system_prompt = system_prompt
        self.agent_id = agent_id
        self.config = AgentConfig(
            max_agent_steps=max_agent_steps,
            max_tool_calls_per_turn=max_tool_calls_per_turn,
            max_retries_per_action=max_retries_per_action,
            agent_timeout_seconds=agent_timeout_seconds,
            tool_timeout_seconds=tool_timeout_seconds,
            enable_planning=enable_planning,
            enable_replanning=enable_replanning,
            enable_agent_activity=enable_agent_activity,
        )
        self.loop = AgentLoop(planner=Planner())

    def _prepare_messages(self, messages: List[Message]) -> List[Message]:
        """Prepend system prompt if not present in messages list."""
        if not messages or messages[0].role != Role.SYSTEM:
            return [Message(role=Role.SYSTEM, content=self.system_prompt)] + list(messages)
        return list(messages)

    def _extract_goal(self, messages: List[Message]) -> str:
        """Extract the latest user goal from message history."""
        for msg in reversed(messages):
            if msg.role in (Role.USER, "user", "USER"):
                return msg.content or ""
        return "Process input"

    def _create_runtime_context(
        self,
        task: AgentTask,
        conversation_id: Optional[str] = None,
    ) -> AgentContext:
        """Construct isolated AgentContext for a run."""
        state = AgentState(
            task_id=task.id,
            conversation_id=conversation_id or task.conversation_id,
            user_goal=task.user_goal,
            max_iterations=self.config.max_agent_steps,
        )
        return AgentContext(
            task=task,
            state=state,
            registry=self.registry,
            executor=self.executor,
            provider=self.provider,
            config=self.config,
            conversation_id=conversation_id or task.conversation_id,
        )

    async def chat(
        self,
        messages: List[Message],
        context: Optional[ToolContext] = None,
    ) -> Message:
        """Process messages through multi-step AgentLoop and return final response message."""
        conv_id = context.conversation_id if context else "conv_default"
        goal = self._extract_goal(messages)

        task = AgentTask(
            user_goal=goal,
            conversation_id=conv_id,
        )
        agent_ctx = self._create_runtime_context(task, conversation_id=conv_id)

        accumulated_content = []
        async for event in self.loop.run(task=task, context=agent_ctx, conversation_history=messages):
            if event.type == "chunk" and event.content:
                accumulated_content.append(event.content)
            elif event.type == "agent_completed" and event.content:
                if not accumulated_content:
                    accumulated_content.append(event.content)

        return Message(
            role=Role.ASSISTANT,
            content="".join(accumulated_content) or "Completed execution.",
        )

    async def chat_stream(
        self,
        messages: List[Message],
        context: Optional[ToolContext] = None,
        runtime_context: Optional[AgentContext] = None,
    ) -> AsyncIterator[AgentEvent]:
        """Stream autonomous agent lifecycle events and text deltas."""
        conv_id = context.conversation_id if context else "conv_default"
        goal = self._extract_goal(messages)

        task = runtime_context.task if runtime_context else AgentTask(
            user_goal=goal,
            conversation_id=conv_id,
        )
        agent_ctx = runtime_context or self._create_runtime_context(task, conversation_id=conv_id)

        async for event in self.loop.run(task=task, context=agent_ctx, conversation_history=messages):
            yield event
