"""API routes for Phase 7 Self-Evaluation, Verification results, and Retries."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.database import get_db
from backend.app.db.repositories.agent_task_repo import AgentTaskRepository
from backend.app.db.repositories.evaluation_repo import EvaluationRepository
from backend.app.db.repositories.message_repo import MessageRepository
from backend.app.evaluation.service import EvaluationService
from backend.app.schemas.evaluation import (
    EvaluationIssueResponse,
    EvaluationResponse,
    ManualVerifyRequest,
    RetryAttemptResponse,
    VerificationResultResponse,
)

router = APIRouter(tags=["evaluation"])


@router.get(
    "/tasks/{task_id}/evaluation",
    response_model=EvaluationResponse,
    summary="Get latest evaluation report for a task",
)
async def get_task_evaluation(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve the latest evaluation score, status, issues, and verifications for an agent task."""
    repo = EvaluationRepository(db)
    evaluation = await repo.get_latest_evaluation_by_task(task_id)
    if not evaluation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "EVALUATION_NOT_FOUND", "message": f"No evaluation record found for task '{task_id}'."},
        )
    return evaluation


@router.get(
    "/tasks/{task_id}/evaluation/issues",
    response_model=List[EvaluationIssueResponse],
    summary="List issues detected during evaluation",
)
async def get_task_evaluation_issues(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve quality defects and missing requirement issues found during self-evaluation."""
    repo = EvaluationRepository(db)
    evaluation = await repo.get_latest_evaluation_by_task(task_id)
    if not evaluation:
        return []
    return await repo.list_issues_by_evaluation(evaluation.id)


@router.get(
    "/tasks/{task_id}/evaluation/verifications",
    response_model=List[VerificationResultResponse],
    summary="List claim verifications for a task",
)
async def get_task_verifications(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve claim and calculation verification breakdown."""
    repo = EvaluationRepository(db)
    evaluation = await repo.get_latest_evaluation_by_task(task_id)
    if not evaluation:
        return []
    return await repo.list_verifications_by_evaluation(evaluation.id)


@router.get(
    "/tasks/{task_id}/retries",
    response_model=List[RetryAttemptResponse],
    summary="List reflection and recovery retry attempts",
)
async def get_task_retries(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve recovery retry history and diagnosed failure types for a task."""
    repo = EvaluationRepository(db)
    return await repo.list_retries_by_task(task_id)


@router.post(
    "/tasks/{task_id}/verify",
    response_model=EvaluationResponse,
    summary="Trigger on-demand verification for a task",
)
async def trigger_manual_verification(
    task_id: str,
    payload: ManualVerifyRequest,
    db: AsyncSession = Depends(get_db),
):
    """Run immediate evaluation and verification against task observations and candidate response."""
    task_repo = AgentTaskRepository(db)
    task = await task_repo.get_task_by_id(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task '{task_id}' not found."},
        )

    # Resolve candidate response if not provided in payload
    candidate_response = payload.candidate_response
    if not candidate_response:
        msg_repo = MessageRepository(db)
        messages = await msg_repo.list_by_conversation(task.conversation_id)
        assistant_msgs = [m for m in messages if m.role == "assistant"]
        candidate_response = assistant_msgs[-1].content if assistant_msgs else ""

    # Fetch observations
    observations = [
        {
            "observation_type": obs.observation_type,
            "tool_name": obs.tool_name,
            "success": obs.success,
            "output": obs.output,
            "error": obs.error,
        }
        for obs in (task.observations or [])
    ]

    service = EvaluationService(session=db)
    eval_result = await service.evaluate_task(
        task_id=task.id,
        user_goal=task.user_goal,
        candidate_response=candidate_response or "",
        plan=task.plan,
        observations=observations,
    )

    repo = EvaluationRepository(db)
    db_eval = await repo.get_evaluation_by_id(eval_result.evaluation_id)
    if not db_eval:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "EVAL_PERSIST_ERROR", "message": "Failed to load generated evaluation record."},
        )

    return db_eval
