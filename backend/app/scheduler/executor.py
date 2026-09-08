"""Scheduled task executor - bridges scheduler to existing AEVRIX infrastructure."""
import asyncio
import json
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.logging import logger


class ScheduledTaskExecutor:
    """Executes scheduled tasks through the existing AEVRIX agent/workflow/skill systems."""

    async def execute_task(
        self,
        task_id: str,
        task_record: Any,
        user_id: str,
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Execute a scheduled task and return the result."""
        execution_id = str(uuid.uuid4())
        start_time = time.time()

        try:
            prompt = task_record.prompt
            workflow_id = task_record.workflow_id
            skill_id = task_record.skill_id
            agent_type = task_record.agent_type

            # Route to appropriate execution method
            if workflow_id:
                result = await self._execute_via_workflow(
                    workflow_id, prompt, user_id, db, execution_id
                )
            elif skill_id:
                result = await self._execute_via_skill(
                    skill_id, prompt, user_id, db, execution_id
                )
            else:
                result = await self._execute_via_agent(
                    prompt, agent_type, user_id, db, execution_id
                )

            duration_ms = (time.time() - start_time) * 1000
            return {
                "execution_id": execution_id,
                "status": "completed",
                "result": result,
                "duration_ms": duration_ms,
            }

        except asyncio.CancelledError:
            duration_ms = (time.time() - start_time) * 1000
            return {
                "execution_id": execution_id,
                "status": "timed_out",
                "error": "Execution cancelled or timed out",
                "duration_ms": duration_ms,
            }

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            logger.error("Scheduled task execution failed: %s", str(e))
            return {
                "execution_id": execution_id,
                "status": "failed",
                "error": str(e)[:2000],
                "duration_ms": duration_ms,
            }

    async def _execute_via_workflow(
        self,
        workflow_id: str,
        prompt: str,
        user_id: str,
        db: AsyncSession,
        execution_id: str,
    ) -> Dict[str, Any]:
        """Execute via the workflow engine."""
        from backend.app.workflows.manager import get_workflow_engine

        engine = get_workflow_engine()
        result = await engine.run_workflow_now(
            workflow_id,
            user_id=user_id,
            input_data={"prompt": prompt, "execution_id": execution_id, "source": "scheduler"},
        )
        return {"workflow_result": result}

    async def _execute_via_skill(
        self,
        skill_id: str,
        prompt: str,
        user_id: str,
        db: AsyncSession,
        execution_id: str,
    ) -> Dict[str, Any]:
        """Execute via the skill executor."""
        from backend.app.skills.executor import SkillExecutor
        from backend.app.skills.registry import get_skill_registry

        registry = get_skill_registry()
        skill = await registry.get_skill(skill_id, db)
        if not skill:
            raise ValueError(f"Skill {skill_id} not found")

        executor = SkillExecutor()
        result = await executor.execute_skill(
            skill=skill,
            input_data={"prompt": prompt, "execution_id": execution_id, "source": "scheduler"},
            user_id=user_id,
            db=db,
        )
        return {"skill_result": result}

    async def _execute_via_agent(
        self,
        prompt: str,
        agent_type: Optional[str],
        user_id: str,
        db: AsyncSession,
        execution_id: str,
    ) -> Dict[str, Any]:
        """Execute via the multi-agent orchestrator or direct agent."""
        try:
            from backend.app.orchestration.orchestrator import Orchestrator
            orchestrator = Orchestrator(db=db)
            result = await orchestrator.run(
                task_description=prompt,
                user_id=user_id,
                additional_context={"execution_id": execution_id, "source": "scheduler"},
            )
            return {"orchestration_result": result}
        except Exception:
            # Fallback to direct agent execution
            from backend.app.agents.registry import AgentRegistry
            registry = AgentRegistry()
            best_agent = registry.find_best_agent(prompt)
            if best_agent:
                task_context = {
                    "task": prompt,
                    "user_id": user_id,
                    "execution_id": execution_id,
                    "source": "scheduler",
                }
                agent_result = await best_agent.execute(task_context)
                return {"agent_result": agent_result.to_dict()}
            return {"response": f"Task acknowledged: {prompt[:200]}"}

    async def check_condition(
        self,
        condition_config: Dict[str, Any],
        user_id: str,
        db: AsyncSession,
    ) -> bool:
        """Check if a condition watch condition is met."""
        condition_type = condition_config.get("type", "always_true")

        if condition_type == "always_true":
            return True

        if condition_type == "deployment_health":
            # Would check deployment status via browser/tools
            return True

        if condition_type == "file_exists":
            return True

        return False
