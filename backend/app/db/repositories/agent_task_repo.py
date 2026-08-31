"""Repository for Agent Task, Step, and Observation persistence."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import AgentObservationDB, AgentStepDB, AgentTaskDB


def utc_now() -> datetime:
    return datetime.now(tz=timezone.utc)


class AgentTaskRepository:
    """Repository handling database operations for Agent Tasks, Steps, and Observations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_task(
        self,
        task_id: str,
        conversation_id: str,
        user_goal: str,
        status: str = "pending",
        plan: Optional[Dict[str, Any]] = None,
    ) -> AgentTaskDB:
        """Create and persist a new AgentTask record."""
        task = AgentTaskDB(
            id=task_id,
            conversation_id=conversation_id,
            user_goal=user_goal,
            status=status,
            plan=json.dumps(plan) if plan else None,
            created_at=utc_now(),
        )
        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)
        return task

    async def get_task_by_id(self, task_id: str) -> Optional[AgentTaskDB]:
        """Fetch an AgentTask by ID with related steps and observations."""
        stmt = select(AgentTaskDB).where(AgentTaskDB.id == task_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_tasks_by_conversation(self, conversation_id: str) -> List[AgentTaskDB]:
        """List all tasks associated with a conversation."""
        stmt = (
            select(AgentTaskDB)
            .where(AgentTaskDB.conversation_id == conversation_id)
            .order_by(AgentTaskDB.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def update_task_status(
        self,
        task_id: str,
        status: str,
        error: Optional[str] = None,
        duration_ms: Optional[float] = None,
        plan: Optional[Dict[str, Any]] = None,
    ) -> Optional[AgentTaskDB]:
        """Update status, error, and completion data for a task."""
        task = await self.get_task_by_id(task_id)
        if not task:
            return None

        task.status = status
        if error is not None:
            task.error = error
        if duration_ms is not None:
            task.duration_ms = duration_ms
        if plan is not None:
            task.plan = json.dumps(plan)
        if status in ("completed", "failed", "cancelled", "max_iterations"):
            task.completed_at = utc_now()

        await self.session.commit()
        await self.session.refresh(task)
        return task

    async def create_step(
        self,
        task_id: str,
        step_number: int,
        description: str,
        tool_name: Optional[str] = None,
        status: str = "pending",
        action_type: Optional[str] = None,
        action_arguments: Optional[Dict[str, Any]] = None,
    ) -> AgentStepDB:
        """Create and persist a step record."""
        step = AgentStepDB(
            task_id=task_id,
            step_number=step_number,
            description=description,
            tool_name=tool_name,
            status=status,
            action_type=action_type,
            action_arguments=json.dumps(action_arguments) if action_arguments else None,
            started_at=utc_now(),
        )
        self.session.add(step)
        await self.session.commit()
        await self.session.refresh(step)
        return step

    async def update_step(
        self,
        step_id: str,
        status: str,
        duration_ms: Optional[float] = None,
    ) -> Optional[AgentStepDB]:
        """Update a step status."""
        stmt = select(AgentStepDB).where(AgentStepDB.id == step_id)
        result = await self.session.execute(stmt)
        step = result.scalar_one_or_none()
        if not step:
            return None

        step.status = status
        if duration_ms is not None:
            step.duration_ms = duration_ms
        if status in ("completed", "failed", "skipped"):
            step.completed_at = utc_now()

        await self.session.commit()
        await self.session.refresh(step)
        return step

    async def list_steps_by_task(self, task_id: str) -> List[AgentStepDB]:
        """List steps of a specific task."""
        stmt = (
            select(AgentStepDB)
            .where(AgentStepDB.task_id == task_id)
            .order_by(AgentStepDB.step_number.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_observation(
        self,
        task_id: str,
        step_number: int,
        observation_type: str,
        tool_name: Optional[str] = None,
        success: bool = True,
        output: Optional[Any] = None,
        error: Optional[Any] = None,
    ) -> AgentObservationDB:
        """Create and persist an observation record."""
        output_str = json.dumps(output) if isinstance(output, (dict, list)) else (str(output) if output is not None else None)
        error_str = json.dumps(error) if isinstance(error, (dict, list)) else (str(error) if error is not None else None)

        obs = AgentObservationDB(
            task_id=task_id,
            step_number=step_number,
            observation_type=observation_type,
            tool_name=tool_name,
            success=success,
            output=output_str,
            error=error_str,
            created_at=utc_now(),
        )
        self.session.add(obs)
        await self.session.commit()
        await self.session.refresh(obs)
        return obs

    async def list_observations_by_task(self, task_id: str) -> List[AgentObservationDB]:
        """List observations of a specific task."""
        stmt = (
            select(AgentObservationDB)
            .where(AgentObservationDB.task_id == task_id)
            .order_by(AgentObservationDB.step_number.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
