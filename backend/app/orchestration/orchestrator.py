"""Central orchestrator coordinating multi-agent task execution."""
import asyncio
import json
import logging
import time
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Callable, Dict, List, Optional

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
    """Central controller for multi-agent task orchestration."""
    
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
            agent_timeout=self.settings.MAX_AGENT_DURATION,
        )
        self.aggregator = ResultAggregator()
        self.approval_manager = ApprovalManager(
            expiry_seconds=self.settings.APPROVAL_EXPIRY_SECONDS,
        )
        self.cancellation_manager = CancellationManager()
    
    async def execute(
        self,
        user_goal: str,
        conversation_id: Optional[str] = None,
        user_id: str = "default_user",
        additional_context: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[OrchestratorEvent]:
        """Execute a complex task through multi-agent orchestration."""
        start_time = time.perf_counter()
        
        # Emit planning start
        yield OrchestratorEvent("orchestration_started", {"user_goal": user_goal})
        
        # 1. Plan
        yield OrchestratorEvent("planning_started", {"user_goal": user_goal})
        plan = self.planner.plan(user_goal)
        graph = plan.to_task_graph()
        
        yield OrchestratorEvent("planning_completed", {
            "task_count": len(graph.get_all_nodes()),
            "graph": graph.to_dict(),
        })
        
        # Register cancellation
        cancel_event = self.cancellation_manager.register_task(user_goal)
        
        try:
            # 2. Execute tasks
            yield OrchestratorEvent("execution_started", {
                "task_count": len(graph.get_all_nodes()),
            })
            
            # Main execution loop
            while not graph.is_complete():
                # Check cancellation
                if self.cancellation_manager.is_cancelled(user_goal):
                    yield OrchestratorEvent("orchestration_cancelled")
                    return
                
                # Check for expired approvals
                self.approval_manager.check_expired()
                
                # Check timeouts
                timed_out = self.scheduler.check_timeouts(graph)
                for tid in timed_out:
                    yield OrchestratorEvent("task_timeout", {"task_id": tid})
                
                # Get ready tasks
                ready_tasks = self.scheduler.schedule_ready_tasks(graph)
                
                if not ready_tasks and self.scheduler.running_count == 0:
                    # No tasks ready and nothing running - dead end or complete
                    break
                
                # Execute ready tasks
                running_coros = []
                for node in ready_tasks:
                    node.status = TaskStatus.RUNNING
                    yield OrchestratorEvent("task_started", {
                        "task_id": node.task_id,
                        "agent_type": node.agent_type,
                        "description": node.task_description[:200],
                    })
                    
                    coro = self._execute_and_report(node, graph, additional_context, user_goal)
                    running_coros.append((node.task_id, coro))
                
                # Run tasks concurrently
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
                            if result.status == "completed":
                                graph.mark_completed(task_id, result.to_dict())
                                yield OrchestratorEvent("task_completed", {
                                    "task_id": task_id,
                                    "agent_type": graph.get_node(task_id).agent_type if graph.get_node(task_id) else "unknown",
                                })
                            elif result.status == "cancelled":
                                yield OrchestratorEvent("task_cancelled", {"task_id": task_id})
                            else:
                                # Handle failure with retry
                                node_obj = graph.get_node(task_id)
                                if node_obj and node_obj.retry_count < node_obj.max_retries:
                                    node_obj.retry_count += 1
                                    node_obj.status = TaskStatus.RETRYING
                                    yield OrchestratorEvent("task_retrying", {
                                        "task_id": task_id,
                                        "attempt": node_obj.retry_count,
                                    })
                                else:
                                    graph.mark_failed(task_id, result.summary)
                                    yield OrchestratorEvent("task_failed", {
                                        "task_id": task_id,
                                        "error": result.summary,
                                    })
                
                # Small delay to prevent busy loop
                await asyncio.sleep(0.1)
            
            # 3. Aggregate results
            yield OrchestratorEvent("aggregation_started")
            aggregated = self.aggregator.aggregate(graph, user_goal)
            
            # Check for conflicts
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
            
            yield OrchestratorEvent("orchestration_completed", aggregated)
            
        except asyncio.CancelledError:
            self.cancellation_manager.cancel_all(graph)
            yield OrchestratorEvent("orchestration_cancelled")
        except Exception as e:
            logger.exception(f"Orchestration error: {e}")
            yield OrchestratorEvent("orchestration_failed", {"error": str(e)})
        finally:
            self.cancellation_manager.unregister_task(user_goal)
    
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
    
    def needs_orchestration(self, user_goal: str) -> bool:
        """Determine if the user goal needs multi-agent orchestration."""
        if not self.settings.ENABLE_MULTI_AGENT:
            return False
        return self.router.needs_multi_agent(user_goal)
