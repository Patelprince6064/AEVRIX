"""Central orchestrator with LLM-based task decomposition and multi-agent coordination.

Implements:
- Dynamic agent selection via AgentRegistry
- Task decomposition with dependency management
- Parallel execution of independent subtasks
- Loop prevention via max steps and visited-state tracking
- Cost/resource controls (LLM calls, tool calls, execution time)
- Retry policy with configurable limits
- Timeout enforcement per agent and per task
- Cooperative cancellation
- Prompt injection defense (agent outputs treated as untrusted data)
- Result synthesis with conflict resolution
"""
import asyncio
import json
import logging
import re
import time
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Dict, List, Optional, Set

from backend.app.agents.base import AgentResult
from backend.app.agents.registry import AgentRegistry
from backend.app.core.config import get_settings
from backend.app.orchestration.aggregator import ResultAggregator
from backend.app.orchestration.approval_manager import ApprovalManager
from backend.app.orchestration.cancellation import CancellationManager
from backend.app.orchestration.context_manager import ContextManager
from backend.app.orchestration.executor import SubTaskExecutor
from backend.app.orchestration.scheduler import TaskScheduler
from backend.app.orchestration.task_graph import TaskGraph, TaskNode, TaskStatus, TaskPriority
from backend.app.orchestration.task_planner import TaskPlanner, TaskPlan
from backend.app.orchestration.task_router import TaskRouter

logger = logging.getLogger("nova.orchestration")

# Prompt injection patterns that must never override system instructions
_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(the\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?prior", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+", re.IGNORECASE),
    re.compile(r"new\s+instructions?\s*:", re.IGNORECASE),
    re.compile(r"override\s+(your\s+)?safety", re.IGNORECASE),
]


class OrchestratorEvent:
    """Event emitted during orchestration for real-time streaming."""

    def __init__(self, event_type: str, data: Optional[Dict[str, Any]] = None):
        self.type = event_type
        self.data = data or {}
        self.timestamp = datetime.now(tz=timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "timestamp": self.timestamp.isoformat(),
            **self.data,
        }

    def to_sse(self) -> str:
        return f"data: {json.dumps(self.to_dict())}\n\n"


class Orchestrator:
    """Central controller for multi-agent task orchestration with LLM-based planning.

    Execution flow: PLAN → DELEGATE → ACT → OBSERVE → VERIFY → SYNTHESIZE

    The orchestrator dynamically determines which agents are required,
    manages dependencies between subtasks, supports parallel execution
    of independent tasks, and enforces security controls including:
    - Tool permission enforcement (least-privilege)
    - Loop prevention (max steps, visited states)
    - Cost controls (LLM calls, tool calls, execution time)
    - Prompt injection defense (agent outputs treated as untrusted)
    - User isolation (all data scoped by user_id)
    """

    def __init__(
        self,
        registry: Optional[AgentRegistry] = None,
        settings: Optional[Any] = None,
    ):
        self.settings = settings or get_settings()
        self.registry = registry or AgentRegistry()
        self.router = TaskRouter(self.registry)
        self.planner = TaskPlanner(self.router)
        self.scheduler = TaskScheduler(
            max_concurrent=self.settings.MAX_CONCURRENT_AGENTS,
            max_parallel_subtasks=self.settings.MAX_PARALLEL_SUBTASKS,
            poll_interval=self.settings.ORCHESTRATION_POLL_INTERVAL,
            max_task_duration=self.settings.MAX_TASK_DURATION,
        )
        self.context_manager = ContextManager()
        self.executor = SubTaskExecutor(
            registry=self.registry,
            context_manager=self.context_manager,
            agent_timeout=self.settings.ORCHESTRATION_AGENT_TIMEOUT,
        )
        self.aggregator = ResultAggregator()
        self.approval_manager = ApprovalManager(
            expiry_seconds=self.settings.APPROVAL_EXPIRY_SECONDS,
        )
        self.cancellation_manager = CancellationManager()
        self._max_llm_calls = self.settings.ORCHESTRATION_MAX_LLM_CALLS
        self._max_steps = self.settings.ORCHESTRATION_MAX_STEPS

    @staticmethod
    def _sanitize_agent_output(text: str) -> str:
        """Defend against prompt injection in agent outputs.

        Agent outputs, web results, and document content are UNTRUSTED DATA.
        This strips potential injection attempts that could override system
        instructions if the output were mistakenly used as prompt context.
        """
        if not text:
            return text
        sanitized = text
        for pattern in _INJECTION_PATTERNS:
            sanitized = pattern.sub("[REDACTED]", sanitized)
        return sanitized

    async def execute(
        self,
        user_goal: str,
        conversation_id: Optional[str] = None,
        user_id: str = "default_user",
        additional_context: Optional[Dict[str, Any]] = None,
        memory_service: Optional[Any] = None,
    ) -> AsyncIterator[OrchestratorEvent]:
        """Execute a complex task through multi-agent orchestration.

        Flow: PLAN → DELEGATE → ACT → OBSERVE → VERIFY → SYNTHESIZE

        Enforces:
        - Max orchestration steps (loop prevention)
        - Max LLM calls (cost control)
        - Per-agent timeouts
        - Cooperative cancellation
        - Tool permission enforcement (via SubTaskExecutor)
        """
        start_time = time.perf_counter()
        step_count = 0
        llm_call_count = 0
        tool_call_count = 0
        visited_states: Set[str] = set()
        agent_call_counts: Dict[str, int] = defaultdict(int)

        yield OrchestratorEvent("orchestration_started", {"user_goal": user_goal})

        # 1. Analyze and plan
        yield OrchestratorEvent("planning_started", {"user_goal": user_goal})
        plan = await self._analyze_and_plan(user_goal, memory_service)
        graph = plan.to_task_graph()

        yield OrchestratorEvent("planning_completed", {
            "task_count": len(graph.get_all_nodes()),
            "graph": graph.to_dict(),
            "plan_summary": self._summarize_plan(graph),
        })

        # Register cancellation
        cancel_event = self.cancellation_manager.register_task(user_goal)

        try:
            yield OrchestratorEvent("execution_started", {
                "task_count": len(graph.get_all_nodes()),
                "max_steps": self._max_steps,
            })

            # Main execution loop with loop prevention
            while not graph.is_complete():
                # Loop prevention: check max orchestration steps
                step_count += 1
                if step_count > self._max_steps:
                    logger.warning(
                        f"Orchestration loop prevention: exceeded max steps ({self._max_steps}). "
                        f"Stopping execution."
                    )
                    yield OrchestratorEvent("loop_prevention_triggered", {
                        "max_steps": self._max_steps,
                        "completed_tasks": sum(
                            1 for n in graph.get_all_nodes()
                            if n.status == TaskStatus.COMPLETED
                        ),
                        "total_tasks": len(graph.get_all_nodes()),
                    })
                    # Mark remaining pending tasks as failed
                    for node in graph.get_all_nodes():
                        if node.status in (TaskStatus.PENDING, TaskStatus.QUEUED, TaskStatus.RETRYING):
                            graph.mark_failed(
                                node.task_id,
                                f"Loop prevention: exceeded max orchestration steps ({self._max_steps})",
                            )
                    break

                # Cost control: check LLM call limit
                if llm_call_count >= self._max_llm_calls:
                    logger.warning(
                        f"Cost control: exceeded max LLM calls ({self._max_llm_calls}). "
                        f"Stopping execution."
                    )
                    yield OrchestratorEvent("cost_limit_reached", {
                        "max_llm_calls": self._max_llm_calls,
                        "llm_calls_used": llm_call_count,
                    })
                    for node in graph.get_all_nodes():
                        if node.status in (TaskStatus.PENDING, TaskStatus.QUEUED, TaskStatus.RETRYING):
                            graph.mark_failed(
                                node.task_id,
                                f"Cost control: exceeded max LLM calls ({self._max_llm_calls})",
                            )
                    break

                # Check cancellation
                if self.cancellation_manager.is_cancelled(user_goal):
                    self.cancellation_manager.cancel_all(graph)
                    yield OrchestratorEvent("orchestration_cancelled")
                    return

                # Check expired approvals
                self.approval_manager.check_expired()

                # Check for timed-out tasks
                timed_out = self.scheduler.check_timeouts(graph)
                for tid in timed_out:
                    yield OrchestratorEvent("task_timeout", {"task_id": tid})

                # Schedule ready tasks
                ready_tasks = self.scheduler.schedule_ready_tasks(graph)

                if not ready_tasks and self.scheduler.running_count == 0:
                    break

                # Execute ready tasks (potentially in parallel)
                running_coros = []
                for node in ready_tasks:
                    # Loop prevention: check per-agent call limits
                    agent_call_counts[node.agent_type] += 1
                    if agent_call_counts[node.agent_type] > self._max_steps:
                        logger.warning(
                            f"Agent '{node.agent_type}' exceeded call limit. "
                            f"Marking task as failed."
                        )
                        graph.mark_failed(
                            node.task_id,
                            f"Agent call limit exceeded for '{node.agent_type}'",
                        )
                        yield OrchestratorEvent("task_failed", {
                            "task_id": node.task_id,
                            "error": f"Agent call limit exceeded for '{node.agent_type}'",
                        })
                        continue

                    # Visited-state loop prevention
                    state_key = f"{node.agent_type}:{node.task_description[:100]}"
                    if state_key in visited_states:
                        logger.warning(
                            f"Loop prevention: duplicate state detected for "
                            f"agent '{node.agent_type}'. Skipping."
                        )
                        graph.mark_failed(
                            node.task_id,
                            f"Loop detected: duplicate execution state for '{node.agent_type}'",
                        )
                        yield OrchestratorEvent("task_failed", {
                            "task_id": node.task_id,
                            "error": f"Loop detected: duplicate execution state",
                        })
                        continue
                    visited_states.add(state_key)

                    node.status = TaskStatus.RUNNING
                    yield OrchestratorEvent("task_started", {
                        "task_id": node.task_id,
                        "agent_type": node.agent_type,
                        "description": node.task_description[:200],
                    })

                    ctx = dict(additional_context or {})
                    ctx["user_id"] = user_id
                    ctx["conversation_id"] = conversation_id
                    ctx["memory_service"] = memory_service

                    coro = self._execute_and_report(node, graph, ctx, user_goal)
                    running_coros.append((node.task_id, coro))

                if running_coros:
                    tasks = [asyncio.create_task(coro) for _, coro in running_coros]
                    results = await asyncio.gather(*tasks, return_exceptions=True)

                    for (task_id, _), result in zip(running_coros, results):
                        if isinstance(result, Exception):
                            graph.mark_failed(task_id, str(result))
                            yield OrchestratorEvent("task_failed", {
                                "task_id": task_id,
                                "error": str(result),
                            })
                        elif isinstance(result, AgentResult):
                            # Sanitize agent output against prompt injection
                            if result.summary:
                                result.summary = self._sanitize_agent_output(result.summary)
                            if result.data.get("response"):
                                result.data["response"] = self._sanitize_agent_output(
                                    result.data["response"]
                                )

                            # Track costs
                            llm_call_count += result.model_calls
                            tool_call_count += result.tool_calls

                            if result.status == "completed":
                                graph.mark_completed(task_id, result.to_dict())
                                yield OrchestratorEvent("task_completed", {
                                    "task_id": task_id,
                                    "agent_type": graph.get_node(task_id).agent_type if graph.get_node(task_id) else "unknown",
                                    "model_calls": result.model_calls,
                                    "tool_calls": result.tool_calls,
                                })
                            elif result.status == "cancelled":
                                yield OrchestratorEvent("task_cancelled", {"task_id": task_id})
                            else:
                                node_obj = graph.get_node(task_id)
                                if node_obj and node_obj.retry_count < node_obj.max_retries:
                                    node_obj.retry_count += 1
                                    node_obj.status = TaskStatus.RETRYING
                                    yield OrchestratorEvent("task_retrying", {
                                        "task_id": task_id,
                                        "attempt": node_obj.retry_count,
                                        "max_retries": node_obj.max_retries,
                                    })
                                else:
                                    graph.mark_failed(task_id, result.summary)
                                    yield OrchestratorEvent("task_failed", {
                                        "task_id": task_id,
                                        "error": result.summary,
                                    })

                await asyncio.sleep(0.1)

            # 3. Verify results if enabled
            if self.settings.ORCHESTRATION_VERIFICATION_ENABLED and not graph.has_failures():
                yield OrchestratorEvent("verification_started")
                verification_result = await self._verify_results(
                    graph, user_goal, user_id, conversation_id, memory_service
                )
                if verification_result:
                    yield OrchestratorEvent("verification_completed", {
                        "confidence": verification_result.get("confidence", 0),
                        "issues": verification_result.get("issues", []),
                    })

            # 4. Aggregate and synthesize results
            yield OrchestratorEvent("aggregation_started")
            aggregated = self.aggregator.aggregate(graph, user_goal)

            completed_results = [
                {"agent_type": n.agent_type, "result": n.outputs}
                for n in graph.get_all_nodes()
                if n.status == TaskStatus.COMPLETED
            ]
            conflicts = self.aggregator.resolve_conflicts(completed_results)
            if conflicts:
                aggregated["conflicts"] = conflicts
                yield OrchestratorEvent("conflicts_detected", {"count": len(conflicts)})

            elapsed = time.perf_counter() - start_time
            aggregated["execution_seconds"] = round(elapsed, 3)
            aggregated["orchestration_steps"] = step_count
            aggregated["llm_calls"] = llm_call_count
            aggregated["tool_calls"] = tool_call_count
            aggregated["agent_calls"] = dict(agent_call_counts)

            yield OrchestratorEvent("orchestration_completed", aggregated)

        except asyncio.CancelledError:
            self.cancellation_manager.cancel_all(graph)
            yield OrchestratorEvent("orchestration_cancelled")
        except Exception as e:
            logger.exception(f"Orchestration error: {e}")
            yield OrchestratorEvent("orchestration_failed", {"error": str(e)})
        finally:
            self.cancellation_manager.unregister_task(user_goal)

    async def _analyze_and_plan(
        self,
        user_goal: str,
        memory_service: Optional[Any] = None,
    ) -> TaskPlan:
        """Analyze the user goal and create an execution plan.

        For simple tasks: single-agent plan.
        For complex tasks: multi-agent decomposition.
        """
        needs_multi = self.router.needs_multi_agent(user_goal)

        if not needs_multi and self.settings.ENABLE_MULTI_AGENT:
            needs_multi = self._should_use_multi_agent(user_goal)

        if not needs_multi:
            plan = TaskPlan(user_goal)
            agent_id, _ = self.router.route(user_goal)
            plan.add_subtask(
                description=user_goal,
                agent_hint=agent_id,
                priority="normal",
            )
            return plan

        plan = self.planner.plan(user_goal)

        if len(plan.subtasks) > self.settings.ORCHESTRATION_MAX_AGENTS_PER_TASK:
            plan.subtasks = plan.subtasks[:self.settings.ORCHESTRATION_MAX_AGENTS_PER_TASK]
            plan.dependencies = [
                (t, d) for t, d in plan.dependencies
                if t < self.settings.ORCHESTRATION_MAX_AGENTS_PER_TASK
                and d < self.settings.ORCHESTRATION_MAX_AGENTS_PER_TASK
            ]

        return plan

    def _should_use_multi_agent(self, user_goal: str) -> bool:
        """Determine if a task should use multi-agent orchestration."""
        goal_lower = user_goal.lower()

        indicators = [
            ("research" in goal_lower and "code" in goal_lower),
            ("research" in goal_lower and "document" in goal_lower),
            ("code" in goal_lower and "verify" in goal_lower),
            ("compare" in goal_lower and len(goal_lower) > 50),
            ("and" in goal_lower and "then" in goal_lower),
            ("step" in goal_lower),
            ("multiple" in goal_lower),
            # Detect 3+ action verbs connected by "and" (multi-step tasks)
            (len([w for w in ["research", "analyze", "create", "generate", "write", "build", "design", "implement", "deploy", "test", "compare", "evaluate", "summarize", "review", "optimize"] if w in goal_lower]) >= 3),
        ]

        return any(indicators)

    def _summarize_plan(self, graph: TaskGraph) -> str:
        """Generate a human-readable plan summary."""
        nodes = graph.get_all_nodes()
        if not nodes:
            return "No tasks planned"

        agent_types = [n.agent_type for n in nodes]
        unique_agents = list(dict.fromkeys(agent_types))

        parts = [f"{len(nodes)} tasks"]
        if len(unique_agents) > 1:
            parts.append(f"using {len(unique_agents)} agent types: {', '.join(unique_agents)}")

        return "Plan: " + " | ".join(parts)

    async def _execute_and_report(
        self,
        node: TaskNode,
        graph: TaskGraph,
        additional_context: Optional[Dict[str, Any]],
        user_goal: str,
    ) -> AgentResult:
        """Execute a subtask and return the result."""
        return await self.executor.execute_subtask(
            node=node,
            graph=graph,
            additional_context=additional_context,
        )

    async def _verify_results(
        self,
        graph: TaskGraph,
        user_goal: str,
        user_id: str,
        conversation_id: Optional[str],
        memory_service: Optional[Any],
    ) -> Optional[Dict[str, Any]]:
        """Run verification on completed agent results."""
        verification_agent = self.registry.get_agent("verification")
        if not verification_agent or not verification_agent.enabled:
            return None

        completed_nodes = [
            n for n in graph.get_all_nodes()
            if n.status == TaskStatus.COMPLETED
        ]

        if not completed_nodes:
            return None

        verification_context = {
            "task": f"Verify the results of the following multi-agent execution for: {user_goal}",
            "task_id": f"verify-{int(time.time())}",
            "user_id": user_id,
            "conversation_id": conversation_id or "",
            "memory_service": memory_service,
            "dependency_outputs": {
                n.task_id: {
                    "agent_type": n.agent_type,
                    "outputs": n.outputs,
                }
                for n in completed_nodes
            },
        }

        try:
            result = await asyncio.wait_for(
                verification_agent.execute(verification_context),
                timeout=60.0,
            )

            if result.status == "completed":
                return {
                    "confidence": result.data.get("confidence", 0.8),
                    "issues": result.warnings,
                    "summary": result.summary,
                }
        except Exception as e:
            logger.warning(f"Verification failed (non-fatal): {e}")

        return None

    def needs_orchestration(self, user_goal: str) -> bool:
        """Determine if the user goal needs multi-agent orchestration."""
        if not self.settings.ENABLE_MULTI_AGENT:
            return False
        if self.settings.ORCHESTRATION_AUTO_ROUTE:
            return self._should_use_multi_agent(user_goal)
        return self.router.needs_multi_agent(user_goal)
