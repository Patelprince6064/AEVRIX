"""Database repository for Phase 8 Multi-Agent Orchestration."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import (
    AgentMessageDB,
    ApprovalDB,
    JobRunDB,
    OrchestratedTaskDB,
    SubTaskDB,
    TaskDependencyDB,
    TaskUsageDB,
)


class OrchestrationRepository:
    """Repository handling persistence and queries for orchestrated tasks."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_task(
        self,
        user_goal: str,
        user_id: str,
        conversation_id: Optional[str] = None,
        priority: str = "normal",
    ) -> OrchestratedTaskDB:
        task = OrchestratedTaskDB(
            user_goal=user_goal,
            user_id=user_id,
            conversation_id=conversation_id,
            priority=priority,
            status="pending",
        )
        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)
        return task

    async def get_task(self, task_id: str) -> Optional[OrchestratedTaskDB]:
        result = await self.session.execute(
            select(OrchestratedTaskDB).where(OrchestratedTaskDB.id == task_id)
        )
        return result.scalar_one_or_none()

    async def update_task_status(
        self,
        task_id: str,
        status: str,
        result_json: Optional[str] = None,
        error: Optional[str] = None,
    ) -> Optional[OrchestratedTaskDB]:
        result = await self.session.execute(
            select(OrchestratedTaskDB).where(OrchestratedTaskDB.id == task_id)
        )
        task = result.scalar_one_or_none()
        if not task:
            return None

        task.status = status
        if status == "running" and task.started_at is None:
            task.started_at = datetime.now(tz=timezone.utc)
        if status in ("completed", "failed", "cancelled"):
            task.completed_at = datetime.now(tz=timezone.utc)
        if result_json is not None:
            task.result_json = result_json
        if error is not None:
            task.error = error

        await self.session.commit()
        await self.session.refresh(task)
        return task

    async def list_user_tasks(
        self, user_id: str, limit: int = 20
    ) -> List[OrchestratedTaskDB]:
        stmt = (
            select(OrchestratedTaskDB)
            .where(OrchestratedTaskDB.user_id == user_id)
            .order_by(desc(OrchestratedTaskDB.created_at))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_subtask(
        self,
        orchestrated_task_id: str,
        agent_type: str,
        task_description: str,
        priority: str = "normal",
        max_retries: int = 3,
    ) -> SubTaskDB:
        subtask = SubTaskDB(
            orchestrated_task_id=orchestrated_task_id,
            agent_type=agent_type,
            task_description=task_description,
            priority=priority,
            max_retries=max_retries,
            status="pending",
        )
        self.session.add(subtask)
        await self.session.commit()
        await self.session.refresh(subtask)
        return subtask

    async def get_subtask(self, subtask_id: str) -> Optional[SubTaskDB]:
        result = await self.session.execute(
            select(SubTaskDB).where(SubTaskDB.id == subtask_id)
        )
        return result.scalar_one_or_none()

    async def update_subtask_status(
        self,
        subtask_id: str,
        status: str,
        outputs_json: Optional[str] = None,
        error: Optional[str] = None,
    ) -> Optional[SubTaskDB]:
        result = await self.session.execute(
            select(SubTaskDB).where(SubTaskDB.id == subtask_id)
        )
        subtask = result.scalar_one_or_none()
        if not subtask:
            return None

        subtask.status = status
        if status == "running" and subtask.started_at is None:
            subtask.started_at = datetime.now(tz=timezone.utc)
        if status in ("completed", "failed", "cancelled"):
            subtask.completed_at = datetime.now(tz=timezone.utc)
        if outputs_json is not None:
            subtask.outputs_json = outputs_json
        if error is not None:
            subtask.error = error

        await self.session.commit()
        await self.session.refresh(subtask)
        return subtask

    async def list_subtasks(self, orchestrated_task_id: str) -> List[SubTaskDB]:
        stmt = (
            select(SubTaskDB)
            .where(SubTaskDB.orchestrated_task_id == orchestrated_task_id)
            .order_by(SubTaskDB.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def add_dependency(
        self, task_id: str, depends_on_task_id: str
    ) -> TaskDependencyDB:
        dep = TaskDependencyDB(
            task_id=task_id,
            depends_on_task_id=depends_on_task_id,
        )
        self.session.add(dep)
        await self.session.commit()
        await self.session.refresh(dep)
        return dep

    async def get_dependencies(self, task_id: str) -> List[TaskDependencyDB]:
        stmt = (
            select(TaskDependencyDB)
            .where(TaskDependencyDB.task_id == task_id)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_message(
        self,
        orchestrated_task_id: str,
        sender_subtask_id: Optional[str],
        receiver_subtask_id: Optional[str],
        message_type: str,
        payload: Dict[str, Any],
    ) -> AgentMessageDB:
        msg = AgentMessageDB(
            orchestrated_task_id=orchestrated_task_id,
            sender_subtask_id=sender_subtask_id,
            receiver_subtask_id=receiver_subtask_id,
            message_type=message_type,
            payload_json=json.dumps(payload),
        )
        self.session.add(msg)
        await self.session.commit()
        await self.session.refresh(msg)
        return msg

    async def list_messages(self, orchestrated_task_id: str) -> List[AgentMessageDB]:
        stmt = (
            select(AgentMessageDB)
            .where(AgentMessageDB.orchestrated_task_id == orchestrated_task_id)
            .order_by(AgentMessageDB.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_approval(
        self,
        orchestrated_task_id: str,
        subtask_id: Optional[str],
        agent_type: Optional[str],
        action: str,
        reason: Optional[str],
        risk_level: str,
        expires_at: Optional[datetime] = None,
    ) -> ApprovalDB:
        approval = ApprovalDB(
            orchestrated_task_id=orchestrated_task_id,
            subtask_id=subtask_id,
            agent_type=agent_type,
            action=action,
            reason=reason,
            risk_level=risk_level,
            status="pending",
            expires_at=expires_at,
        )
        self.session.add(approval)
        await self.session.commit()
        await self.session.refresh(approval)
        return approval

    async def get_approval(self, approval_id: str) -> Optional[ApprovalDB]:
        result = await self.session.execute(
            select(ApprovalDB).where(ApprovalDB.id == approval_id)
        )
        return result.scalar_one_or_none()

    async def update_approval_status(
        self, approval_id: str, status: str
    ) -> Optional[ApprovalDB]:
        result = await self.session.execute(
            select(ApprovalDB).where(ApprovalDB.id == approval_id)
        )
        approval = result.scalar_one_or_none()
        if not approval:
            return None

        approval.status = status
        if status in ("approved", "rejected"):
            approval.resolved_at = datetime.now(tz=timezone.utc)

        await self.session.commit()
        await self.session.refresh(approval)
        return approval

    async def list_pending_approvals(
        self, orchestrated_task_id: str
    ) -> List[ApprovalDB]:
        stmt = (
            select(ApprovalDB)
            .where(
                ApprovalDB.orchestrated_task_id == orchestrated_task_id,
                ApprovalDB.status == "pending",
            )
            .order_by(ApprovalDB.created_at)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_job_run(
        self, orchestrated_task_id: str, status: str = "pending"
    ) -> JobRunDB:
        job = JobRunDB(
            orchestrated_task_id=orchestrated_task_id,
            status=status,
        )
        self.session.add(job)
        await self.session.commit()
        await self.session.refresh(job)
        return job

    async def update_job_run(
        self,
        job_id: str,
        status: str,
        error: Optional[str] = None,
    ) -> Optional[JobRunDB]:
        result = await self.session.execute(
            select(JobRunDB).where(JobRunDB.id == job_id)
        )
        job = result.scalar_one_or_none()
        if not job:
            return None

        job.status = status
        if status == "running" and job.started_at is None:
            job.started_at = datetime.now(tz=timezone.utc)
        if status in ("completed", "failed", "cancelled"):
            job.completed_at = datetime.now(tz=timezone.utc)
        if error is not None:
            job.error = error

        await self.session.commit()
        await self.session.refresh(job)
        return job

    async def create_usage(self, orchestrated_task_id: str) -> TaskUsageDB:
        usage = TaskUsageDB(
            orchestrated_task_id=orchestrated_task_id,
        )
        self.session.add(usage)
        await self.session.commit()
        await self.session.refresh(usage)
        return usage

    async def update_usage(
        self, orchestrated_task_id: str, **kwargs: Any
    ) -> Optional[TaskUsageDB]:
        result = await self.session.execute(
            select(TaskUsageDB).where(
                TaskUsageDB.orchestrated_task_id == orchestrated_task_id
            )
        )
        usage = result.scalar_one_or_none()
        if not usage:
            return None

        for key, value in kwargs.items():
            if hasattr(usage, key) and value is not None:
                setattr(usage, key, value)

        await self.session.commit()
        await self.session.refresh(usage)
        return usage

    async def get_usage(self, orchestrated_task_id: str) -> Optional[TaskUsageDB]:
        result = await self.session.execute(
            select(TaskUsageDB).where(
                TaskUsageDB.orchestrated_task_id == orchestrated_task_id
            )
        )
        return result.scalar_one_or_none()
