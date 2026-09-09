"""Chat Service coordinating FastAPI, AevrixAgent, Planning, Tool Execution, and Persistence."""
import asyncio
import json
import logging
import time
from typing import AsyncIterator, Dict, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from agent.core.agent import NovaAgent
from agent.core.context import AgentContext
from agent.core.message import Message, Role
from agent.core.state import AgentState
from agent.core.task import AgentTask
from agent.models.base import LLMProvider, LLMProviderError, LLMRateLimitError
from agent.models.providers.mock_provider import MockProvider
from agent.models.providers.openai_provider import OpenAIProvider
from agent.tools.builtin import create_default_tool_registry
from agent.tools.context import ToolContext
from agent.tools.executor import ToolExecutor
from backend.app.core.config import Settings, get_settings
from backend.app.core.logging import logger
from backend.app.db.models import Conversation, Message as DBMessage
from backend.app.db.repositories.agent_task_repo import AgentTaskRepository
from backend.app.db.repositories.conversation_repo import ConversationRepository
from backend.app.db.repositories.message_repo import MessageRepository
from backend.app.db.repositories.tool_execution_repo import ToolExecutionRepository
from backend.app.db.repositories.web_source_repo import WebSourceRepository
from backend.app.schemas.chat import ChatMessageCreate
from backend.app.services.conversation_service import ConversationNotFoundError
from backend.app.memory.service import MemoryService
from backend.app.evaluation.service import EvaluationService
from backend.app.orchestration.orchestrator import Orchestrator, OrchestratorEvent
from backend.app.agents.registry import AgentRegistry

logger = logging.getLogger("nova.chat_service")

# In-memory registry for active task cancellation signals
ACTIVE_TASK_CANCELLATIONS: Dict[str, asyncio.Event] = {}

# LLM concurrency control - prevents uncontrolled concurrent API calls
_llm_semaphore: asyncio.Semaphore | None = None


def get_llm_semaphore() -> asyncio.Semaphore:
    """Get or create the global LLM concurrency semaphore."""
    global _llm_semaphore
    if _llm_semaphore is None:
        settings = get_settings()
        _llm_semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_LLM_CALLS)
    return _llm_semaphore


def register_active_task(task_id: str, cancel_event: asyncio.Event) -> None:
    """Register an in-flight task cancellation event."""
    ACTIVE_TASK_CANCELLATIONS[task_id] = cancel_event


def unregister_active_task(task_id: str) -> None:
    """Remove a finished task from the cancellation registry."""
    ACTIVE_TASK_CANCELLATIONS.pop(task_id, None)


def cancel_active_task(task_id: str) -> bool:
    """Trigger cooperative cancellation for a running task."""
    event = ACTIVE_TASK_CANCELLATIONS.get(task_id)
    if event:
        event.set()
        logger.info(f"Cancellation signal sent to task {task_id}")
        return True
    return False


def get_llm_provider(settings: Settings | None = None) -> LLMProvider:
    """Factory function to build LLMProvider based on configuration."""
    settings = settings or get_settings()
    provider_name = settings.LLM_PROVIDER.lower().strip()

    if provider_name == "openai":
        if not settings.LLM_API_KEY:
            logger.warning("OpenAI provider selected but LLM_API_KEY is empty. Falling back to MockProvider.")
            return MockProvider(model="nova-mock-v2")
        return OpenAIProvider(
            api_key=settings.LLM_API_KEY,
            model=settings.LLM_MODEL,
            base_url=settings.LLM_BASE_URL,
        )
    else:
        return MockProvider(model=settings.LLM_MODEL or "nova-mock-v2")


def get_nova_agent(settings: Settings | None = None) -> NovaAgent:
    """Factory function to construct NovaAgent with Tool Registry and Executor."""
    settings = settings or get_settings()
    provider = get_llm_provider(settings)
    registry = create_default_tool_registry()
    executor = ToolExecutor(
        registry=registry,
        default_timeout_seconds=settings.TOOL_TIMEOUT_SECONDS,
    )

    return NovaAgent(
        provider=provider,
        registry=registry,
        executor=executor,
        max_tool_calls_per_turn=settings.MAX_TOOL_CALLS_PER_TURN,
        max_agent_steps=settings.MAX_AGENT_STEPS,
        max_retries_per_action=settings.MAX_RETRIES_PER_ACTION,
        agent_timeout_seconds=settings.AGENT_TIMEOUT_SECONDS,
        tool_timeout_seconds=settings.TOOL_TIMEOUT_SECONDS,
        enable_planning=settings.ENABLE_PLANNING,
        enable_replanning=settings.ENABLE_REPLANNING,
        enable_agent_activity=settings.ENABLE_AGENT_ACTIVITY,
    )


class ChatService:
    """Service handling chat interactions, autonomous planning, and SSE execution."""

    def __init__(self, session: AsyncSession, agent: NovaAgent | None = None):
        self.session = session
        self.conv_repo = ConversationRepository(session)
        self.msg_repo = MessageRepository(session)
        self.tool_repo = ToolExecutionRepository(session)
        self.task_repo = AgentTaskRepository(session)
        self.web_repo = WebSourceRepository(session)
        self.agent = agent or get_nova_agent()
        self.memory_service = MemoryService(session)
        self.evaluation_service = EvaluationService(session=session)
        self.settings = get_settings()
        self.orchestrator: Orchestrator | None = None
        self._agent_registry: AgentRegistry | None = None

    def _get_orchestrator(self) -> Orchestrator:
        """Lazy-init the orchestrator for multi-agent tasks."""
        if self.orchestrator is None:
            self.orchestrator = Orchestrator()
        return self.orchestrator

    def _needs_multi_agent(self, message: str) -> bool:
        """Determine if a message should be routed to multi-agent orchestration."""
        try:
            orchestrator = self._get_orchestrator()
            return orchestrator.needs_orchestration(message)
        except Exception:
            return False


    async def _get_conversation_or_raise(self, conversation_id: str) -> Conversation:
        conversation = await self.conv_repo.get_by_id(conversation_id, load_messages=True)
        if not conversation:
            raise ConversationNotFoundError(f"Conversation with id '{conversation_id}' not found.")
        return conversation

    def _convert_db_to_agent_messages(self, db_messages: list[DBMessage]) -> list[Message]:
        """Convert database messages to decoupled Agent Message objects."""
        agent_msgs = []
        for msg in db_messages:
            agent_msgs.append(
                Message(
                    role=Role.USER if msg.role == "user" else (Role.ASSISTANT if msg.role == "assistant" else (Role.TOOL if msg.role == "tool" else Role.SYSTEM)),
                    content=msg.content or "",
                    created_at=msg.created_at,
                )
            )
        return agent_msgs

    async def send_message_sync(
        self, data: ChatMessageCreate
    ) -> Tuple[DBMessage, DBMessage]:
        """Send a message and get complete response with autonomous agent planning and execution."""
        start_time = time.perf_counter()
        logger.info(f"Chat execution started for conv_id={data.conversation_id}")

        conversation = await self._get_conversation_or_raise(data.conversation_id)

        # 1. Store user message in DB
        user_msg = await self.msg_repo.create(
            conversation_id=conversation.id,
            role="user",
            content=data.message.strip(),
        )

        if conversation.title in ("New Conversation", "New Chat", "NEW SESSION") and len(conversation.messages) <= 1:
            snippet = data.message.strip()[:30] + ("..." if len(data.message.strip()) > 30 else "")
            await self.conv_repo.update_title(conversation.id, snippet)

        # 2. Load conversation history
        history = await self.msg_repo.list_by_conversation(conversation.id)
        agent_messages = self._convert_db_to_agent_messages(history)

        # 3. Call NovaAgent with Context
        tool_ctx = ToolContext(
            conversation_id=conversation.id,
            message_id=user_msg.id,
            memory_service=self.memory_service,
        )

        logger.info(f"Agent request started for conv_id={conversation.id}")
        response_msg = await self.agent.chat(agent_messages, context=tool_ctx)
        logger.info(f"Agent response completed for conv_id={conversation.id}")

        # 4. Store assistant message in DB
        assistant_msg = await self.msg_repo.create(
            conversation_id=conversation.id,
            role="assistant",
            content=response_msg.content,
        )

        # 5. Extract and store memories from turn
        try:
            turn_text = f"User: {data.message.strip()}\nAEVRIX: {response_msg.content}"
            await self.memory_service.extract_and_store(
                user_id="default_user",
                conversation_turn=turn_text,
                conversation_id=conversation.id,
            )
        except Exception as e:
            logger.warning(f"Memory extraction failed (non-fatal): {e}")

        elapsed = time.perf_counter() - start_time
        logger.info(f"Chat execution completed in {elapsed:.3f}s for conv_id={conversation.id}")
        return user_msg, assistant_msg


    async def stream_chat_response(
        self, data: ChatMessageCreate
    ) -> AsyncIterator[str]:
        """Stream autonomous agent lifecycle events, plans, tool calls, and text tokens via SSE."""
        start_time = time.perf_counter()
        logger.info(f"Streaming chat execution started for conv_id={data.conversation_id}")

        task_id = None
        cancel_event = asyncio.Event()

        try:
            conversation = await self._get_conversation_or_raise(data.conversation_id)

            # 1. Store user message
            user_msg = await self.msg_repo.create(
                conversation_id=conversation.id,
                role="user",
                content=data.message.strip(),
            )

            if conversation.title in ("New Conversation", "New Chat", "NEW SESSION") and len(conversation.messages) <= 1:
                snippet = data.message.strip()[:30] + ("..." if len(data.message.strip()) > 30 else "")
                await self.conv_repo.update_title(conversation.id, snippet)

            # Emit initial user message saved event
            yield f"data: {json.dumps({'type': 'user_message', 'message_id': user_msg.id, 'conversation_id': conversation.id})}\n\n"

            # Check if this task needs multi-agent orchestration
            use_multi_agent = False
            if self.settings.ENABLE_MULTI_AGENT and self.settings.ORCHESTRATION_AUTO_ROUTE:
                try:
                    use_multi_agent = self._needs_multi_agent(data.message.strip())
                except Exception as e:
                    logger.warning(f"Multi-agent routing check failed (falling back to single-agent): {e}")

            if use_multi_agent:
                async for event in self._stream_multi_agent(
                    data=data,
                    conversation=conversation,
                    user_msg=user_msg,
                    start_time=start_time,
                    task_id=None,
                    cancel_event=cancel_event,
                ):
                    yield event
                return

            # 2. Initialize Task & Context
            task = AgentTask(
                user_goal=data.message.strip(),
                conversation_id=conversation.id,
            )
            task_id = task.id
            register_active_task(task_id, cancel_event)

            # Persist initial task to database
            await self.task_repo.create_task(
                task_id=task.id,
                conversation_id=conversation.id,
                user_goal=task.user_goal,
                status="planning",
            )

            history = await self.msg_repo.list_by_conversation(conversation.id)
            agent_messages = self._convert_db_to_agent_messages(history)

            state = AgentState(
                task_id=task.id,
                conversation_id=conversation.id,
                user_goal=task.user_goal,
                max_iterations=self.agent.config.max_agent_steps,
            )

            runtime_ctx = AgentContext(
                task=task,
                state=state,
                registry=self.agent.registry,
                executor=self.agent.executor,
                provider=self.agent.provider,
                config=self.agent.config,
                conversation_id=conversation.id,
                user_id="default_user",
                memory_service=self.memory_service,
                cancellation_event=cancel_event,
            )

            tool_ctx = ToolContext(
                conversation_id=conversation.id,
                message_id=user_msg.id,
                user_id="default_user",
                memory_service=self.memory_service,
            )


            # 3. Retrieve relevant document chunks for RAG context
            document_sources = []
            try:
                doc_chunks = await self.memory_service.retrieve_document_context(
                    user_id="default_user",
                    query=data.message.strip(),
                    top_k=5,
                )
                if doc_chunks:
                    document_sources = [
                        {
                            "filename": c.filename,
                            "page_number": c.page_number,
                            "similarity_score": c.similarity_score,
                            "citation": c.to_citation(),
                        }
                        for c in doc_chunks
                    ]
                    yield f"data: {json.dumps({'type': 'document_sources', 'sources': document_sources})}\n\n"
            except Exception as e:
                logger.warning(f"Document source retrieval failed (non-fatal): {e}")

            # 4. Stream from NovaAgent Loop
            accumulated_chunks: list[str] = []
            current_plan_data: Optional[dict] = None

            async for event in self.agent.chat_stream(
                agent_messages,
                context=tool_ctx,
                runtime_context=runtime_ctx,
            ):
                event_dict = event.to_dict()

                # Persist state and plan updates to DB
                if event.type == "planning_complete" and event.plan:
                    current_plan_data = event.plan
                    await self.task_repo.update_task_status(
                        task_id=task.id,
                        status="executing",
                        plan=event.plan,
                    )

                elif event.type == "agent_step_start":
                    await self.task_repo.create_step(
                        task_id=task.id,
                        step_number=event.step_number or 1,
                        description=f"Executing iteration step {event.step_number}",
                        status="in_progress",
                    )

                elif event.type == "tool_execution_complete":
                    tc = event.tool_call or {}
                    tr = event.tool_result or {}
                    tool_name = tc.get("name", "unknown")
                    output_data = tr.get("output")

                    await self.tool_repo.create(
                        conversation_id=conversation.id,
                        tool_name=tool_name,
                        arguments=tc.get("arguments", {}),
                        status="completed",
                        result=output_data,
                        message_id=user_msg.id,
                        duration_ms=tr.get("duration_ms", 0.0),
                    )

                    # Persist web sources discovered during web_search or open_url
                    try:
                        if tool_name == "web_search" and isinstance(output_data, dict):
                            results_list = output_data.get("results", [])
                            for r in results_list:
                                if isinstance(r, dict) and r.get("url"):
                                    await self.web_repo.get_or_create_source(
                                        agent_task_id=task.id,
                                        url=r["url"],
                                        title=r.get("title", ""),
                                        domain=r.get("source", ""),
                                        source_type="search_result",
                                        meta_info={"snippet": r.get("snippet", "")},
                                    )
                        elif tool_name in ("open_url", "extract_page", "browser_open") and isinstance(output_data, dict):
                            page_url = output_data.get("url")
                            if page_url:
                                src = await self.web_repo.get_or_create_source(
                                    agent_task_id=task.id,
                                    url=page_url,
                                    title=output_data.get("title", ""),
                                    domain=output_data.get("metadata", {}).get("domain", ""),
                                    source_type="webpage",
                                    meta_info=output_data.get("metadata", {}),
                                )
                                page_content = output_data.get("content")
                                if page_content:
                                    await self.web_repo.store_page_content(
                                        source_id=src.id,
                                        content=page_content,
                                    )
                    except Exception as e:
                        logger.warning(f"Failed to persist web source: {str(e)}")


                elif event.type == "tool_execution_error":
                    tc = event.tool_call or {}
                    tr = event.tool_result or {}
                    err = event.error or {}
                    await self.tool_repo.create(
                        conversation_id=conversation.id,
                        tool_name=tc.get("name", "unknown"),
                        arguments=tc.get("arguments", {}),
                        status="failed",
                        error=err.get("message", "Tool execution failed"),
                        message_id=user_msg.id,
                        duration_ms=tr.get("duration_ms", 0.0),
                    )

                elif event.type == "observation_received" and event.observation:
                    obs = event.observation
                    await self.task_repo.create_observation(
                        task_id=task.id,
                        step_number=event.step_number or 1,
                        observation_type=obs.get("type", "tool_result"),
                        tool_name=obs.get("tool_name"),
                        success=obs.get("success", True),
                        output=obs.get("output"),
                        error=obs.get("error"),
                    )

                elif event.type == "plan_updated" and event.plan:
                    current_plan_data = event.plan
                    await self.task_repo.update_task_status(
                        task_id=task.id,
                        status="executing",
                        plan=event.plan,
                    )

                elif event.type == "chunk" and event.content:
                    accumulated_chunks.append(event.content)

                elif event.type == "agent_completed":
                    elapsed_ms = (time.perf_counter() - start_time) * 1000
                    await self.task_repo.update_task_status(
                        task_id=task.id,
                        status="completed",
                        duration_ms=elapsed_ms,
                        plan=current_plan_data,
                    )

                elif event.type == "agent_cancelled":
                    elapsed_ms = (time.perf_counter() - start_time) * 1000
                    await self.task_repo.update_task_status(
                        task_id=task.id,
                        status="cancelled",
                        duration_ms=elapsed_ms,
                        error="Execution cancelled by user.",
                    )

                elif event.type == "agent_failed":
                    elapsed_ms = (time.perf_counter() - start_time) * 1000
                    err_msg = event.error.get("message") if isinstance(event.error, dict) else str(event.error)
                    await self.task_repo.update_task_status(
                        task_id=task.id,
                        status=event.status or "failed",
                        duration_ms=elapsed_ms,
                        error=err_msg,
                    )

                # Emit standardized SSE data packet
                yield f"data: {json.dumps(event_dict)}\n\n"

            full_response = "".join(accumulated_chunks)
            logger.info(f"Streaming Agent Loop completed ({len(full_response)} chars) for conv_id={conversation.id}")

            # 4. Self-Evaluation & Verification Phase
            try:
                yield f"data: {json.dumps({'type': 'evaluation_started', 'task_id': task.id})}\n\n"

                # Extract observations for evaluation
                task_record = await self.task_repo.get_task_by_id(task.id)
                task_obs = [
                    {
                        "observation_type": obs.observation_type,
                        "tool_name": obs.tool_name,
                        "success": obs.success,
                        "output": obs.output,
                        "error": obs.error,
                    }
                    for obs in (task_record.observations if task_record else [])
                ]

                eval_result = await self.evaluation_service.evaluate_task(
                    task_id=task.id,
                    user_goal=task.user_goal,
                    candidate_response=full_response,
                    plan=current_plan_data,
                    observations=task_obs,
                )

                # Emit evaluation results event
                eval_event_data = {
                    "type": "evaluation_complete",
                    "task_id": task.id,
                    "status": eval_result.status.value,
                    "score": eval_result.score.to_dict(),
                    "issues_count": len(eval_result.issues),
                    "verifications_count": len(eval_result.verifications),
                    "summary": eval_result.user_visible_explanation,
                    "issues": [
                        {
                            "type": i.issue_type,
                            "severity": i.severity,
                            "description": i.description,
                        }
                        for i in eval_result.issues
                    ],
                    "verifications": [
                        {
                            "claim": v.claim,
                            "state": v.state.value,
                            "confidence": v.confidence,
                            "reason": v.reason,
                        }
                        for v in eval_result.verifications
                    ],
                }
                yield f"data: {json.dumps(eval_event_data)}\n\n"

            except Exception as e:
                logger.warning(f"Self-evaluation failed (non-fatal): {e}")

            # 5. Persist final assistant message
            assistant_msg = await self.msg_repo.create(
                conversation_id=conversation.id,
                role="assistant",
                content=full_response or "Task execution complete.",
            )

            elapsed = time.perf_counter() - start_time
            logger.info(f"Stream execution finished in {elapsed:.3f}s for conv_id={conversation.id}")

            # 6. Emit done event
            yield f"data: {json.dumps({'type': 'done', 'message_id': assistant_msg.id, 'task_id': task.id, 'conversation_id': conversation.id, 'content': assistant_msg.content})}\n\n"


        except ConversationNotFoundError as e:
            logger.error(f"Stream error: Conversation not found - {str(e)}")
            yield f"data: {json.dumps({'type': 'error', 'error': {'code': 'NOT_FOUND', 'message': str(e)}})}\n\n"
        except LLMProviderError as e:
            if e.code == "LLM_RATE_LIMIT_ERROR":
                logger.warning(f"Stream error: Rate limit hit - {str(e)}")
                yield f"data: {json.dumps({'type': 'error', 'error': {'code': 'RATE_LIMITED', 'message': 'AI provider rate limit reached. Please wait and try again shortly.'}})}\n\n"
            elif e.code == "LLM_AUTH_ERROR":
                logger.error(f"Stream error: Authentication failed - {str(e)}")
                yield f"data: {json.dumps({'type': 'error', 'error': {'code': 'AUTH_ERROR', 'message': 'Authentication failed. Please check your API key configuration.'}})}\n\n"
            else:
                logger.error(f"Stream error: LLM provider failure - {str(e)}")
                yield f"data: {json.dumps({'type': 'error', 'error': {'code': e.code, 'message': 'Unable to generate response from AI provider.'}})}\n\n"
        except Exception as e:
            logger.exception(f"Unexpected streaming exception: {str(e)}")
            yield f"data: {json.dumps({'type': 'error', 'error': {'code': 'INTERNAL_ERROR', 'message': 'An unexpected error occurred during generation.'}})}\n\n"
        finally:
            if task_id:
                unregister_active_task(task_id)

    async def _stream_multi_agent(
        self,
        data: ChatMessageCreate,
        conversation: Conversation,
        user_msg: DBMessage,
        start_time: float,
        task_id: str | None,
        cancel_event: asyncio.Event,
    ) -> AsyncIterator[str]:
        """Stream multi-agent orchestration events for complex tasks."""
        orchestrator = self._get_orchestrator()

        try:
            additional_ctx = {
                "conversation_id": conversation.id,
                "user_id": "default_user",
                "memory_service": self.memory_service,
            }

            full_response_parts = []

            async for event in orchestrator.execute(
                user_goal=data.message.strip(),
                conversation_id=conversation.id,
                user_id="default_user",
                additional_context=additional_ctx,
                memory_service=self.memory_service,
            ):
                evt_dict = event.to_dict()

                if event.type == "orchestration_completed":
                    aggregated = event.data
                    final_summary = aggregated.get("summary", "Multi-agent task completed.")
                    full_response_parts.append(final_summary)

                elif event.type == "task_completed":
                    agent_type = event.data.get("agent_type", "unknown")
                    yield f"data: {json.dumps({'type': 'multi_agent_step', 'step': agent_type, 'status': 'completed', 'description': f'{agent_type} agent completed'})}\n\n"

                elif event.type == "task_failed":
                    agent_type = event.data.get("task_id", "unknown")
                    yield f"data: {json.dumps({'type': 'multi_agent_step', 'step': agent_type, 'status': 'failed', 'error': event.data.get('error', 'Unknown error')})}\n\n"

                elif event.type == "verification_completed":
                    yield f"data: {json.dumps({'type': 'multi_agent_verification', 'confidence': event.data.get('confidence', 0), 'issues': event.data.get('issues', [])})}\n\n"

                yield f"data: {json.dumps(evt_dict)}\n\n"

            full_response = "\n\n".join(full_response_parts) if full_response_parts else "Multi-agent task execution completed."

            assistant_msg = await self.msg_repo.create(
                conversation_id=conversation.id,
                role="assistant",
                content=full_response,
            )

            elapsed = time.perf_counter() - start_time
            logger.info(f"Multi-agent stream finished in {elapsed:.3f}s for conv_id={conversation.id}")

            yield f"data: {json.dumps({'type': 'done', 'message_id': assistant_msg.id, 'conversation_id': conversation.id, 'content': assistant_msg.content})}\n\n"

        except Exception as e:
            logger.exception(f"Multi-agent streaming error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'error': {'code': 'MULTI_AGENT_ERROR', 'message': str(e)}})}\n\n"
