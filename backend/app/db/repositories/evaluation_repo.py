"""Database repository for Phase 7 Evaluation, Issues, Verifications, and Retries."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.app.db.models import (
    EvaluationDB,
    EvaluationIssueDB,
    RetryAttemptDB,
    VerificationResultDB,
)


class EvaluationRepository:
    """Repository handling persistence and queries for task evaluations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_evaluation(
        self,
        agent_task_id: str,
        status: str = "pending",
        quality_score: float = 0.0,
        evaluation_type: str = "adaptive",
        dimension_scores: Optional[Dict[str, float]] = None,
        summary: Optional[str] = None,
        evaluation_id: Optional[str] = None,
    ) -> EvaluationDB:
        """Create and store a new task evaluation record."""
        eval_obj = EvaluationDB(
            agent_task_id=agent_task_id,
            status=status,
            quality_score=quality_score,
            evaluation_type=evaluation_type,
            dimension_scores=json.dumps(dimension_scores or {}),
            summary=summary,
        )
        if evaluation_id:
            eval_obj.id = evaluation_id

        self.session.add(eval_obj)
        await self.session.commit()
        await self.session.refresh(eval_obj)
        return eval_obj

    async def update_evaluation(
        self,
        evaluation_id: str,
        status: Optional[str] = None,
        quality_score: Optional[float] = None,
        dimension_scores: Optional[Dict[str, float]] = None,
        summary: Optional[str] = None,
        completed: bool = False,
    ) -> Optional[EvaluationDB]:
        """Update evaluation score, status, and summary."""
        result = await self.session.execute(
            select(EvaluationDB).where(EvaluationDB.id == evaluation_id)
        )
        eval_obj = result.scalar_one_or_none()
        if not eval_obj:
            return None

        if status is not None:
            eval_obj.status = status
        if quality_score is not None:
            eval_obj.quality_score = quality_score
        if dimension_scores is not None:
            eval_obj.dimension_scores = json.dumps(dimension_scores)
        if summary is not None:
            eval_obj.summary = summary
        if completed:
            eval_obj.completed_at = datetime.now(tz=timezone.utc)

        await self.session.commit()
        await self.session.refresh(eval_obj)
        return eval_obj

    async def get_evaluation_by_id(self, evaluation_id: str) -> Optional[EvaluationDB]:
        """Get evaluation record by ID with preloaded issues and verifications."""
        stmt = (
            select(EvaluationDB)
            .where(EvaluationDB.id == evaluation_id)
            .options(
                selectinload(EvaluationDB.issues),
                selectinload(EvaluationDB.verifications),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_evaluation_by_task(self, task_id: str) -> Optional[EvaluationDB]:
        """Get most recent evaluation for a given task."""
        stmt = (
            select(EvaluationDB)
            .where(EvaluationDB.agent_task_id == task_id)
            .order_by(desc(EvaluationDB.created_at))
            .options(
                selectinload(EvaluationDB.issues),
                selectinload(EvaluationDB.verifications),
            )
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_evaluations_by_task(self, task_id: str) -> List[EvaluationDB]:
        """List all evaluations associated with a task."""
        stmt = (
            select(EvaluationDB)
            .where(EvaluationDB.agent_task_id == task_id)
            .order_by(desc(EvaluationDB.created_at))
            .options(
                selectinload(EvaluationDB.issues),
                selectinload(EvaluationDB.verifications),
            )
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def add_issue(
        self,
        evaluation_id: str,
        issue_type: str,
        severity: str,
        description: str,
        evidence_ref: Optional[str] = None,
        resolved: bool = False,
    ) -> EvaluationIssueDB:
        """Add an issue record to an evaluation."""
        issue = EvaluationIssueDB(
            evaluation_id=evaluation_id,
            issue_type=issue_type,
            severity=severity,
            description=description,
            evidence_ref=evidence_ref,
            resolved=resolved,
        )
        self.session.add(issue)
        await self.session.commit()
        await self.session.refresh(issue)
        return issue

    async def add_verification_result(
        self,
        evaluation_id: str,
        claim: str,
        verification_state: str,
        confidence: float = 0.0,
        evidence_id: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> VerificationResultDB:
        """Add a claim verification result to an evaluation."""
        verif = VerificationResultDB(
            evaluation_id=evaluation_id,
            claim=claim,
            verification_state=verification_state,
            confidence=confidence,
            evidence_id=evidence_id,
            reason=reason,
        )
        self.session.add(verif)
        await self.session.commit()
        await self.session.refresh(verif)
        return verif

    async def add_retry_attempt(
        self,
        agent_task_id: str,
        attempt_number: int,
        failure_type: str,
        recovery_action: str,
        result: str = "pending",
        notes: Optional[str] = None,
    ) -> RetryAttemptDB:
        """Log a reflection retry attempt."""
        retry = RetryAttemptDB(
            agent_task_id=agent_task_id,
            attempt_number=attempt_number,
            failure_type=failure_type,
            recovery_action=recovery_action,
            result=result,
            notes=notes,
        )
        self.session.add(retry)
        await self.session.commit()
        await self.session.refresh(retry)
        return retry

    async def list_retries_by_task(self, task_id: str) -> List[RetryAttemptDB]:
        """List retry attempts for an agent task ordered by attempt number."""
        stmt = (
            select(RetryAttemptDB)
            .where(RetryAttemptDB.agent_task_id == task_id)
            .order_by(RetryAttemptDB.attempt_number)
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def list_issues_by_evaluation(self, evaluation_id: str) -> List[EvaluationIssueDB]:
        """List issues for a specific evaluation."""
        stmt = (
            select(EvaluationIssueDB)
            .where(EvaluationIssueDB.evaluation_id == evaluation_id)
            .order_by(desc(EvaluationIssueDB.created_at))
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())

    async def list_verifications_by_evaluation(self, evaluation_id: str) -> List[VerificationResultDB]:
        """List verification results for a specific evaluation."""
        stmt = (
            select(VerificationResultDB)
            .where(VerificationResultDB.evaluation_id == evaluation_id)
            .order_by(desc(VerificationResultDB.created_at))
        )
        res = await self.session.execute(stmt)
        return list(res.scalars().all())
