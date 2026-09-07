"""Subtask executor that dispatches tasks to agents with permission enforcement.

Implements:
- Least-privilege tool permission enforcement
- Agent fallback chain
- Timeout protection per agent execution
- Output validation
- Permission escalation prevention (agents cannot grant themselves extra tools)
"""
import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine, Dict, List, Optional, Set

from backend.app.agents.base import AgentResult, BaseAgent
from backend.app.agents.registry import AgentRegistry
from backend.app.orchestration.context_manager import ContextManager
from backend.app.orchestration.task_graph import TaskGraph, TaskNode, TaskStatus

logger = logging.getLogger("nova.orchestration.executor")


class SubTaskExecutor:
    """Executes individual subtasks by dispatching to the appropriate agent.

    Enforces tool permissions via least-privilege access. Each agent can only
    use tools explicitly listed in its allowed_tools. The executor prevents
    permission escalation — an agent cannot request additional tools at runtime.
    """

    def __init__(
        self,
        registry: AgentRegistry,
        context_manager: Optional[ContextManager] = None,
        agent_timeout: float = 120.0,
    ):
        self.registry = registry
        self.context_manager = context_manager or ContextManager()
        self.agent_timeout = agent_timeout

    async def execute_subtask(
        self,
        node: TaskNode,
        graph: TaskGraph,
        additional_context: Optional[Dict[str, Any]] = None,
    ) -> AgentResult:
        """Execute a single subtask and return the result.

        Execution flow:
        1. Resolve agent (with fallback chain)
        2. Validate agent is enabled
        3. Enforce tool permissions (locked to allowed_tools)
        4. Build controlled task context
        5. Validate input
        6. Execute with timeout
        7. Validate output
        8. Return structured result

        An agent cannot:
        - Request additional permissions at runtime
        - Access tools outside its allowed_tools
        - Modify its own tool permissions
        """
        agent = self.registry.get_agent(node.agent_type)
        if not agent:
            return AgentResult(
                status="failed",
                summary=f"Agent type '{node.agent_type}' not found in registry",
                errors=[f"Unknown agent: {node.agent_type}"],
            )

        # Resolve agent with fallback chain
        if not agent.enabled:
            if agent.fallback_agent_id:
                fallback = self.registry.get_agent(agent.fallback_agent_id)
                if fallback and fallback.enabled:
                    logger.info(
                        f"Agent '{node.agent_type}' disabled, "
                        f"falling back to '{agent.fallback_agent_id}'"
                    )
                    agent = fallback
                else:
                    return AgentResult(
                        status="failed",
                        summary=f"Agent '{node.agent_type}' is disabled and no fallback available",
                        errors=[f"Agent disabled: {node.agent_type}"],
                    )
            else:
                return AgentResult(
                    status="failed",
                    summary=f"Agent '{node.agent_type}' is disabled",
                    errors=[f"Agent disabled: {node.agent_type}"],
                )

        # Lock tool permissions to agent's allowed_tools (least-privilege)
        # An agent cannot grant itself additional permissions
        allowed_tools_snapshot: Set[str] = set(agent.allowed_tools)

        # Build task context with controlled shared data
        task_context = self.context_manager.build_context(
            node=node,
            graph=graph,
            additional_context=additional_context,
        )

        # Inject locked tool permissions into context for agent awareness
        task_context["_allowed_tools"] = list(allowed_tools_snapshot)
        task_context["_agent_id"] = agent.agent_id
        task_context["_permission_level"] = agent.permission_level

        # Validate input
        if not agent.validate_input(task_context):
            return AgentResult(
                status="failed",
                summary=f"Input validation failed for agent '{node.agent_type}'",
                errors=["Invalid task context"],
            )

        # Execute with timeout
        node.status = TaskStatus.RUNNING
        node.started_at = datetime.now(tz=timezone.utc)

        try:
            result = await asyncio.wait_for(
                agent.execute(task_context),
                timeout=self.agent_timeout,
            )

            # Validate output
            if not agent.validate_output(result):
                result = AgentResult(
                    status="failed",
                    summary=f"Output validation failed for agent '{node.agent_type}'",
                    errors=["Invalid agent output"],
                )

            # Update node with result
            node.completed_at = datetime.now(tz=timezone.utc)
            node.outputs = result.to_dict()

            elapsed = (node.completed_at - node.started_at).total_seconds()
            result.execution_seconds = elapsed

            logger.info(
                f"Agent '{node.agent_type}' completed in {elapsed:.2f}s "
                f"(tools={result.tool_calls}, models={result.model_calls})"
            )
            return result

        except asyncio.TimeoutError:
            node.status = TaskStatus.FAILED
            node.error = f"Agent execution timed out after {self.agent_timeout}s"
            node.completed_at = datetime.now(tz=timezone.utc)
            logger.warning(f"Agent '{node.agent_type}' timed out after {self.agent_timeout}s")
            return AgentResult(
                status="failed",
                summary=f"Agent '{node.agent_type}' timed out",
                errors=[node.error],
            )
        except asyncio.CancelledError:
            node.status = TaskStatus.CANCELLED
            node.completed_at = datetime.now(tz=timezone.utc)
            return AgentResult(
                status="cancelled",
                summary=f"Agent '{node.agent_type}' was cancelled",
            )
        except Exception as e:
            logger.exception(f"Agent execution error: {e}")
            node.status = TaskStatus.FAILED
            node.error = str(e)
            node.completed_at = datetime.now(tz=timezone.utc)
            return AgentResult(
                status="failed",
                summary=f"Agent '{node.agent_type}' failed: {str(e)[:200]}",
                errors=[str(e)],
            )

    def check_tool_permissions(self, agent: BaseAgent, tool_name: str) -> bool:
        """Check if an agent has permission to use a specific tool.

        This enforces least-privilege: an agent can only use tools
        explicitly listed in its allowed_tools. Agents cannot escalate
        their own permissions.
        """
        return tool_name in agent.allowed_tools

    def get_allowed_tools(self, agent: BaseAgent) -> List[str]:
        """Return the immutable list of tools an agent is permitted to use."""
        return list(agent.allowed_tools)
