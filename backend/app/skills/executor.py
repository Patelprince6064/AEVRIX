"""Skill execution engine for AEVRIX Phase 16."""
import asyncio
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, AsyncIterator, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.skills.definition import SkillDefinition, SkillStatus
from backend.app.skills.registry import get_skill_registry
from backend.app.db.models import SkillExecutionDB
from backend.app.core.logging import logger


class SkillExecutionEvent:
    """Event emitted during skill execution for streaming."""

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


class SkillExecutor:
    """Executes skills using existing AEVRIX infrastructure."""

    def __init__(self):
        self._running: Dict[str, asyncio.Task] = {}
        self._event_subscribers: Dict[str, List] = {}

    def subscribe_events(self, execution_id: str, callback) -> None:
        if execution_id not in self._event_subscribers:
            self._event_subscribers[execution_id] = []
        self._event_subscribers[execution_id].append(callback)

    def unsubscribe_events(self, execution_id: str) -> None:
        self._event_subscribers.pop(execution_id, None)

    async def _emit_event(self, execution_id: str, event: SkillExecutionEvent) -> None:
        for cb in self._event_subscribers.get(execution_id, []):
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(event)
                else:
                    cb(event)
            except Exception as e:
                logger.warning("Skill event forward error: %s", e)

    async def execute_skill(
        self,
        skill: SkillDefinition,
        input_data: Dict[str, Any],
        user_id: str,
        db: AsyncSession,
        conversation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Execute a skill and return the result."""
        execution_id = str(uuid.uuid4())
        start_time = time.time()

        # Create execution record
        exec_record = SkillExecutionDB(
            id=execution_id,
            skill_id=skill.id,
            skill_version=skill.version,
            user_id=user_id,
            status="running",
            input_data=json.dumps(input_data),
            total_steps=self._count_steps(skill),
        )
        db.add(exec_record)
        await db.flush()

        await self._emit_event(execution_id, SkillExecutionEvent(
            "skill_started",
            {"execution_id": execution_id, "skill_id": skill.id, "skill_name": skill.name}
        ))

        try:
            # Validate input
            self._validate_input(skill, input_data)

            # Check dependencies
            registry = get_skill_registry()
            deps_ok, missing = await registry.check_dependencies(skill, db)
            if not deps_ok:
                raise ValueError(f"Missing dependencies: {', '.join(missing)}")

            # Route execution based on skill configuration
            result = await self._route_execution(
                skill, input_data, user_id, db, execution_id, conversation_id
            )

            duration_ms = (time.time() - start_time) * 1000

            # Update execution record
            exec_record.status = "completed"
            exec_record.output_data = json.dumps(result)
            exec_record.duration_ms = duration_ms
            exec_record.completed_at = datetime.now(tz=timezone.utc)
            exec_record.completed_steps = exec_record.total_steps
            await db.flush()

            await self._emit_event(execution_id, SkillExecutionEvent(
                "skill_completed",
                {
                    "execution_id": execution_id,
                    "status": "completed",
                    "duration_ms": duration_ms,
                }
            ))

            return {
                "execution_id": execution_id,
                "status": "completed",
                "result": result,
                "duration_ms": duration_ms,
                "skill_id": skill.id,
                "skill_name": skill.name,
                "skill_version": skill.version,
            }

        except asyncio.CancelledError:
            exec_record.status = "cancelled"
            exec_record.error_message = "Execution cancelled"
            exec_record.duration_ms = (time.time() - start_time) * 1000
            await db.flush()
            raise

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            exec_record.status = "failed"
            exec_record.error_message = str(e)[:2000]
            exec_record.duration_ms = duration_ms
            exec_record.completed_at = datetime.now(tz=timezone.utc)
            await db.flush()

            await self._emit_event(execution_id, SkillExecutionEvent(
                "skill_failed",
                {
                    "execution_id": execution_id,
                    "status": "failed",
                    "error": str(e),
                    "duration_ms": duration_ms,
                }
            ))

            return {
                "execution_id": execution_id,
                "status": "failed",
                "error": str(e),
                "duration_ms": duration_ms,
                "skill_id": skill.id,
                "skill_name": skill.name,
            }

    async def stream_events(self, execution_id: str) -> AsyncIterator[SkillExecutionEvent]:
        """Stream execution events as an async iterator."""
        queue: asyncio.Queue = asyncio.Queue()

        async def _on_event(event: SkillExecutionEvent):
            await queue.put(event)

        self.subscribe_events(execution_id, _on_event)

        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield event
                    if event.type in ("skill_completed", "skill_failed", "skill_cancelled"):
                        break
                except asyncio.TimeoutError:
                    yield SkillExecutionEvent("heartbeat", {"execution_id": execution_id})
        finally:
            self.unsubscribe_events(execution_id)

    def _validate_input(self, skill: SkillDefinition, input_data: Dict[str, Any]) -> None:
        """Validate input against skill's input schema."""
        if not skill.input_schema:
            return

        required_fields = skill.input_schema.get("required", [])
        for field in required_fields:
            if field not in input_data:
                raise ValueError(f"Missing required input field: {field}")

    def _count_steps(self, skill: SkillDefinition) -> int:
        """Count execution steps for a skill."""
        steps = 1  # At minimum, the skill itself is one step
        if skill.required_agents:
            steps += len(skill.required_agents)
        if skill.workflow_id:
            steps += 2  # workflow start + completion
        return steps

    async def _route_execution(
        self,
        skill: SkillDefinition,
        input_data: Dict[str, Any],
        user_id: str,
        db: AsyncSession,
        execution_id: str,
        conversation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Route skill execution to the appropriate execution method."""

        # If skill has a workflow, use the workflow engine
        if skill.workflow_id:
            return await self._execute_via_workflow(
                skill, input_data, user_id, db, execution_id
            )

        # If skill has agents configured, use multi-agent orchestration
        if skill.required_agents:
            return await self._execute_via_agents(
                skill, input_data, user_id, db, execution_id, conversation_id
            )

        # Fall back to direct tool execution
        return await self._execute_via_tools(
            skill, input_data, user_id, db, execution_id, conversation_id
        )

    async def _execute_via_workflow(
        self,
        skill: SkillDefinition,
        input_data: Dict[str, Any],
        user_id: str,
        db: AsyncSession,
        execution_id: str,
    ) -> Dict[str, Any]:
        """Execute skill via the existing workflow engine."""
        from backend.app.workflows.manager import get_workflow_engine

        engine = get_workflow_engine()

        await self._emit_event(execution_id, SkillExecutionEvent(
            "skill_step_started",
            {"step": "workflow", "workflow_id": skill.workflow_id}
        ))

        try:
            result = await engine.run_workflow_now(
                skill.workflow_id,
                user_id=user_id,
                input_data=input_data,
            )

            await self._emit_event(execution_id, SkillExecutionEvent(
                "skill_step_completed",
                {"step": "workflow", "result_status": result.get("status", "unknown")}
            ))

            return result
        except Exception as e:
            await self._emit_event(execution_id, SkillExecutionEvent(
                "skill_step_failed",
                {"step": "workflow", "error": str(e)}
            ))
            raise

    async def _execute_via_agents(
        self,
        skill: SkillDefinition,
        input_data: Dict[str, Any],
        user_id: str,
        db: AsyncSession,
        execution_id: str,
        conversation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Execute skill via multi-agent orchestration."""
        from backend.app.orchestration.orchestrator import Orchestrator

        orchestrator = Orchestrator(db=db)

        # Build a combined task description
        task_description = self._build_task_description(skill, input_data)

        await self._emit_event(execution_id, SkillExecutionEvent(
            "skill_step_started",
            {"step": "orchestration", "agents": skill.required_agents}
        ))

        try:
            result = await orchestrator.run(
                task_description=task_description,
                user_id=user_id,
                conversation_id=conversation_id,
            )

            await self._emit_event(execution_id, SkillExecutionEvent(
                "skill_step_completed",
                {"step": "orchestration", "result_status": result.get("status", "unknown")}
            ))

            return result
        except Exception as e:
            await self._emit_event(execution_id, SkillExecutionEvent(
                "skill_step_failed",
                {"step": "orchestration", "error": str(e)}
            ))
            raise

    async def _execute_via_tools(
        self,
        skill: SkillDefinition,
        input_data: Dict[str, Any],
        user_id: str,
        db: AsyncSession,
        execution_id: str,
        conversation_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Execute skill via direct tool execution."""
        from backend.app.agents.registry import AgentRegistry
        from agent.tools.registry import ToolRegistry

        agent_registry = AgentRegistry()
        tool_registry = ToolRegistry()

        results = {}

        # Find best agent for this skill's category
        best_agent = agent_registry.find_best_agent(skill.description)
        if best_agent:
            await self._emit_event(execution_id, SkillExecutionEvent(
                "skill_step_started",
                {"step": "agent_execution", "agent": best_agent.agent_id}
            ))

            task_context = {
                "task": skill.description,
                "input": input_data,
                "user_id": user_id,
                "conversation_id": conversation_id,
            }

            agent_result = await best_agent.execute(task_context)
            results["agent_result"] = agent_result.to_dict()

            await self._emit_event(execution_id, SkillExecutionEvent(
                "skill_step_completed",
                {"step": "agent_execution", "status": agent_result.status}
            ))

        # Execute any required tools
        for tool_name in skill.required_tools:
            tool = tool_registry.get(tool_name)
            if tool:
                await self._emit_event(execution_id, SkillExecutionEvent(
                    "skill_step_started",
                    {"step": f"tool_{tool_name}"}
                ))
                try:
                    # Tool execution happens through agent context
                    results[f"tool_{tool_name}"] = {"status": "available"}
                except Exception as e:
                    results[f"tool_{tool_name}"] = {"status": "error", "error": str(e)}

        return results

    def _build_task_description(self, skill: SkillDefinition, input_data: Dict[str, Any]) -> str:
        """Build a task description combining skill definition and input."""
        parts = [skill.description]
        for key, value in input_data.items():
            if isinstance(value, str):
                parts.append(f"{key}: {value}")
            else:
                parts.append(f"{key}: {json.dumps(value)}")
        return "\n".join(parts)
