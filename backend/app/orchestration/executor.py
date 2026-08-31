"""Subtask executor that dispatches tasks to agents."""
import asyncio
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine, Dict, List, Optional

from backend.app.agents.base import AgentResult, BaseAgent
from backend.app.agents.registry import AgentRegistry
from backend.app.orchestration.context_manager import ContextManager
from backend.app.orchestration.task_graph import TaskGraph, TaskNode, TaskStatus

logger = logging.getLogger("nova.orchestration.executor")


class SubTaskExecutor:
    """Executes individual subtasks by dispatching to the appropriate agent."""
    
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
        """Execute a single subtask and return the result."""
        agent = self.registry.get_agent(node.agent_type)
        if not agent:
            return AgentResult(
                status="failed",
                summary=f"Agent type '{node.agent_type}' not found in registry",
                errors=[f"Unknown agent: {node.agent_type}"],
            )
        
        if not agent.enabled:
            # Try fallback
            if agent.fallback_agent_id:
                fallback = self.registry.get_agent(agent.fallback_agent_id)
                if fallback and fallback.enabled:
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
        
        # Build task context with controlled shared data
        task_context = self.context_manager.build_context(
            node=node,
            graph=graph,
            additional_context=additional_context,
        )
        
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
            
            return result
            
        except asyncio.TimeoutError:
            node.status = TaskStatus.FAILED
            node.error = f"Agent execution timed out after {self.agent_timeout}s"
            node.completed_at = datetime.now(tz=timezone.utc)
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
        """Check if an agent has permission to use a specific tool."""
        return tool_name in agent.allowed_tools
