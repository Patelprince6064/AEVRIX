"""Agent Loop orchestrating multi-step autonomous execution, planning, and safety guards."""
import asyncio
import logging
import time
from typing import AsyncIterator, List, Optional

from agent.core.action import Action, ActionType
from agent.core.action_selector import ActionSelector
from agent.core.agent_executor import AgentExecutor
from agent.core.context import AgentContext
from agent.core.events import AgentEvent
from agent.core.message import Message, Role
from agent.core.observation import Observation, ObservationType
from agent.core.planner import Plan, Planner, StepStatus
from agent.core.state import AgentState
from agent.core.task import AgentTask, TaskStatus

logger = logging.getLogger("nova.agent.loop")


class AgentLoop:
    """Central multi-step autonomous execution loop for AEVRIX Agent."""

    def __init__(
        self,
        planner: Optional[Planner] = None,
        action_selector: Optional[ActionSelector] = None,
        executor: Optional[AgentExecutor] = None,
    ):
        self.planner = planner or Planner()
        self.action_selector = action_selector or ActionSelector()
        self.executor = executor or AgentExecutor()

    async def run(
        self,
        task: AgentTask,
        context: AgentContext,
        conversation_history: Optional[List[Message]] = None,
    ) -> AsyncIterator[AgentEvent]:
        """Execute the autonomous agent loop, yielding lifecycle events in real-time."""
        start_time = time.perf_counter()
        logger.info(f"Starting AgentLoop for task_id={task.id}, goal='{task.user_goal}'")

        # 1. Initialize State
        state = context.state
        state.user_goal = task.user_goal
        state.task_id = task.id
        state.conversation_id = task.conversation_id
        state.update_status(TaskStatus.PLANNING)

        yield AgentEvent(
            type="agent_start",
            task_id=task.id,
            status=TaskStatus.PLANNING.value,
            metadata={"goal": task.user_goal},
        )
        yield AgentEvent(
            type="message_start",
            task_id=task.id,
        )

        # 2. Planning phase
        yield AgentEvent(type="planning_start", task_id=task.id)

        if context.config.enable_planning and self.planner.should_plan(task.user_goal):
            plan = self.planner.create_plan(task.user_goal)
        else:
            plan = self.planner.create_direct_plan(task.user_goal)

        state.current_plan = plan
        state.pending_steps = [s.to_dict() for s in plan.steps]
        state.update_status(TaskStatus.EXECUTING)

        yield AgentEvent(
            type="planning_complete",
            task_id=task.id,
            plan=plan.to_dict(),
            status=TaskStatus.EXECUTING.value,
        )

        total_tool_calls = 0
        consecutive_same_tool: dict[str, int] = {}

        # 3. Main Multi-Step Execution Loop
        while state.iteration < state.max_iterations and not state.is_terminal():
            # Check for cancellation
            if context.is_cancelled:
                logger.warning(f"Task {task.id} was cancelled by user.")
                state.update_status(TaskStatus.CANCELLED)
                task.mark_cancelled()
                yield AgentEvent(type="agent_cancelled", task_id=task.id, status=TaskStatus.CANCELLED.value)
                return

            # Check task timeout
            elapsed_seconds = time.perf_counter() - start_time
            if elapsed_seconds > context.config.agent_timeout_seconds:
                logger.error(f"Task {task.id} exceeded timeout limit of {context.config.agent_timeout_seconds}s")
                state.update_status(TaskStatus.FAILED)
                task.mark_failed()
                yield AgentEvent(
                    type="agent_failed",
                    task_id=task.id,
                    error={"code": "TIMEOUT", "message": f"Execution timed out after {context.config.agent_timeout_seconds}s."},
                    status=TaskStatus.FAILED.value,
                )
                return

            # Advance iteration & step counter
            state.advance_iteration()
            step_num = state.iteration
            logger.info(f"AgentLoop step {step_num}/{state.max_iterations} for task {task.id}")

            yield AgentEvent(
                type="agent_step_start",
                task_id=task.id,
                step_number=step_num,
                status=TaskStatus.EXECUTING.value,
            )

            # Update current plan step status
            if state.current_plan:
                current_plan_step = state.current_plan.get_current_step()
                if current_plan_step and current_plan_step.status == StepStatus.PENDING:
                    current_plan_step.mark_in_progress()

            # 4. Memory Retrieval & Action Selection
            memory_context = ""
            document_context = ""
            if context.memory_service:
                try:
                    memory_context = await context.memory_service.retrieve_for_context(
                        user_id=context.user_id,
                        query=task.user_goal,
                        project_id=context.project_id,
                        conversation_id=context.conversation_id,
                    )
                except Exception as e:
                    logger.warning(f"Memory retrieval failed (non-fatal): {e}")
                # Retrieve relevant document chunks for RAG
                try:
                    doc_chunks = await context.memory_service.retrieve_document_context(
                        user_id=context.user_id,
                        query=task.user_goal,
                    )
                    if doc_chunks:
                        document_context = context.memory_service.format_document_context(doc_chunks)
                except Exception as e:
                    logger.warning(f"Document knowledge retrieval failed (non-fatal): {e}")
            elif context.memory_manager:
                try:
                    recalled = await context.memory_manager.recall(
                        query=task.user_goal,
                        user_id=context.user_id,
                        project_id=context.project_id,
                        conversation_id=context.conversation_id,
                    )
                    memory_context = await context.memory_manager.format_context_block(recalled)
                except Exception as e:
                    logger.warning(f"MemoryManager recall failed (non-fatal): {e}")

            action = None
            streamed_chunks = False
            async for ev_type, chunk_text, act in self.action_selector.select_action_stream(
                state=state,
                context=context,
                conversation_history=conversation_history,
                memory_context=memory_context,
                document_context=document_context,
            ):
                if ev_type == "chunk" and chunk_text:
                    streamed_chunks = True
                    yield AgentEvent(type="chunk", task_id=task.id, content=chunk_text)
                elif ev_type == "action" and act:
                    action = act

            if not action:
                action = Action(type=ActionType.FINAL_RESPONSE, content="Completed execution.")

            state.last_action = action

            yield AgentEvent(
                type="action_selected",
                task_id=task.id,
                step_number=step_num,
                action=action.to_dict(),
            )

            # Safety check: tool call limits
            if action.type == ActionType.TOOL_CALL:
                total_tool_calls += 1
                if total_tool_calls > context.config.max_tool_calls_per_turn:
                    logger.warning(f"Task {task.id} exceeded max tool calls ({context.config.max_tool_calls_per_turn})")
                    obs = Observation(
                        step_number=step_num,
                        type=ObservationType.ERROR,
                        tool_name=action.tool_name,
                        success=False,
                        error=f"Maximum tool calls limit ({context.config.max_tool_calls_per_turn}) reached for this turn.",
                    )
                    state.add_observation(obs)
                    yield AgentEvent(type="observation_received", task_id=task.id, step_number=step_num, observation=obs.to_dict())
                    continue

                # Guard: same tool called too many times consecutively → force synthesis
                tname = action.tool_name or ""
                consecutive_same_tool[tname] = consecutive_same_tool.get(tname, 0) + 1
                # Reset counts for other tools
                for k in list(consecutive_same_tool.keys()):
                    if k != tname:
                        consecutive_same_tool[k] = 0
                MAX_SAME_TOOL = 3
                if consecutive_same_tool[tname] > MAX_SAME_TOOL:
                    logger.warning(
                        f"Task {task.id}: tool '{tname}' called {consecutive_same_tool[tname]} times consecutively. "
                        "Forcing final synthesis to avoid infinite loop."
                    )
                    # Build a synthesis action from accumulated observations
                    obs_lines = []
                    for o in state.observations[-MAX_SAME_TOOL:]:
                        if o.success and o.output is not None:
                            obs_lines.append(f"- Step {o.step_number}: {o.output}")
                        elif o.error:
                            obs_lines.append(f"- Step {o.step_number} (failed): {o.error}")
                        else:
                            obs_lines.append(f"- Step {o.step_number}: No result")
                    obs_summary = "\n".join(obs_lines)
                    synth_content = (
                        f"Based on my research, here is what I found:\n\n{obs_summary}\n\n"
                        "I've gathered sufficient information to answer your question."
                    )
                    action = Action(type=ActionType.FINAL_RESPONSE, content=synth_content)
                    state.last_action = action

                yield AgentEvent(
                    type="tool_call_start",
                    task_id=task.id,
                    step_number=step_num,
                    tool_call={"name": action.tool_name, "arguments": action.arguments},
                )
                yield AgentEvent(
                    type="tool_execution_start",
                    task_id=task.id,
                    step_number=step_num,
                    tool_call={"name": action.tool_name, "arguments": action.arguments},
                )

            # 5. Execute Action
            observation = await self.executor.execute_action(
                action=action,
                step_number=step_num,
                context=context,
            )
            state.add_observation(observation)

            # Emit tool execution event
            if action.type == ActionType.TOOL_CALL:
                if observation.success:
                    yield AgentEvent(
                        type="tool_execution_complete",
                        task_id=task.id,
                        step_number=step_num,
                        tool_call={"name": action.tool_name, "arguments": action.arguments},
                        tool_result={"output": observation.output, "metadata": observation.metadata},
                    )
                else:
                    yield AgentEvent(
                        type="tool_execution_error",
                        task_id=task.id,
                        step_number=step_num,
                        tool_call={"name": action.tool_name, "arguments": action.arguments},
                        tool_result={"output": observation.output, "metadata": observation.metadata},
                        error={"message": observation.error},
                    )

            yield AgentEvent(
                type="observation_received",
                task_id=task.id,
                step_number=step_num,
                observation=observation.to_dict(),
            )

            # 6. Process State Updates & Dynamic Replanning
            if action.type == ActionType.FINAL_RESPONSE:
                state.update_status(TaskStatus.COMPLETED)
                task.mark_completed()
                if state.current_plan:
                    for s in state.current_plan.steps:
                        if s.status in (StepStatus.PENDING, StepStatus.IN_PROGRESS):
                            s.mark_completed(result="Fulfilled in final response")

                # Stream final response content only if not already streamed token-by-token
                if action.content and not streamed_chunks:
                    yield AgentEvent(type="chunk", task_id=task.id, content=action.content)

                # Post-response memory extraction
                if context.memory_service and action.content:
                    try:
                        turn_text = f"User: {task.user_goal}\nAEVRIX: {action.content}"
                        await context.memory_service.extract_and_store(
                            user_id=context.user_id,
                            conversation_turn=turn_text,
                            project_id=context.project_id,
                            conversation_id=context.conversation_id,
                        )
                    except Exception as e:
                        logger.warning(f"Post-turn memory extraction failed: {e}")

                yield AgentEvent(
                    type="agent_completed",
                    task_id=task.id,
                    content=action.content,
                    status=TaskStatus.COMPLETED.value,
                )
                yield AgentEvent(type="message_complete", task_id=task.id)
                return


            elif action.type == ActionType.REPLAN or (not observation.success and context.config.enable_replanning):
                state.consecutive_retries += 1
                if state.consecutive_retries > context.config.max_retries_per_action:
                    logger.warning(f"Exceeded max retries per action ({context.config.max_retries_per_action}). Forcing completion.")
                    error_msg = f"Unable to complete the task after {context.config.max_retries_per_action} attempts. Last error: {observation.error or 'Unknown error'}"
                    state.update_status(TaskStatus.FAILED)
                    task.mark_failed()
                    yield AgentEvent(type="chunk", task_id=task.id, content=error_msg)
                    yield AgentEvent(
                        type="agent_failed",
                        task_id=task.id,
                        content=error_msg,
                        error={"code": "MAX_RETRIES_EXCEEDED", "message": error_msg},
                        status=TaskStatus.FAILED.value,
                    )
                    yield AgentEvent(type="message_complete", task_id=task.id)
                    return
                else:
                    yield AgentEvent(type="retry_start", task_id=task.id, step_number=step_num)
                    if state.current_plan:
                        self.planner.replan(
                            state.current_plan,
                            observation,
                            reason=action.reason or observation.error or "Step adaptation",
                        )
                        yield AgentEvent(
                            type="plan_updated",
                            task_id=task.id,
                            plan=state.current_plan.to_dict(),
                        )
            else:
                state.consecutive_retries = 0
                if state.current_plan:
                    cur_step = state.current_plan.get_current_step()
                    if cur_step and cur_step.status == StepStatus.IN_PROGRESS:
                        cur_step.mark_completed(result=observation.output)
                        state.completed_steps.append(cur_step.to_dict())

        # 7. Step Limit / Max Iterations handling
        if state.iteration >= state.max_iterations and not state.is_terminal():
            logger.warning(f"Agent task {task.id} reached safety step limit of {state.max_iterations}")
            state.update_status(TaskStatus.MAX_ITERATIONS)
            task.mark_max_iterations()
            limit_msg = "I couldn't complete the task within the allowed execution limit."
            yield AgentEvent(type="chunk", task_id=task.id, content=limit_msg)
            yield AgentEvent(
                type="agent_failed",
                task_id=task.id,
                content=limit_msg,
                error={"code": "MAX_ITERATIONS", "message": limit_msg},
                status=TaskStatus.MAX_ITERATIONS.value,
            )
            yield AgentEvent(type="message_complete", task_id=task.id)
