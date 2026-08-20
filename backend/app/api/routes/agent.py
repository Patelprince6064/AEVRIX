"""API endpoints for Agent Tasks, Step inspection, and Task Cancellation."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.database import get_db
from backend.app.db.repositories.agent_task_repo import AgentTaskRepository
from backend.app.schemas.agent import (
    AgentCancelResponse,
    AgentStepResponse,
    AgentTaskResponse,
)
from backend.app.services.chat_service import cancel_active_task

router = APIRouter(prefix="/agent", tags=["agent"])


@router.post(
    "/{task_id}/cancel",
    response_model=AgentCancelResponse,
    summary="Cancel active agent task",
)
async def cancel_task_endpoint(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Cancel a running autonomous agent task by task_id."""
    repo = AgentTaskRepository(db)
    task = await repo.get_task_by_id(task_id)

    # Signal in-memory execution loop if running
    cancelled_in_memory = cancel_active_task(task_id)

    if task:
        if task.status not in ("completed", "failed", "cancelled"):
            await repo.update_task_status(task_id, status="cancelled", error="Cancelled by user request.")
        return AgentCancelResponse(
            task_id=task_id,
            success=True,
            message="Task cancellation signal dispatched successfully.",
        )
    elif cancelled_in_memory:
        return AgentCancelResponse(
            task_id=task_id,
            success=True,
            message="Active in-memory task cancellation signal sent.",
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "TASK_NOT_FOUND", "message": f"Agent task '{task_id}' not found."},
        )


@router.get(
    "/{task_id}",
    response_model=AgentTaskResponse,
    summary="Get agent task details and history",
)
async def get_agent_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get full task details, execution plan, steps, and observations."""
    repo = AgentTaskRepository(db)
    task = await repo.get_task_by_id(task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "TASK_NOT_FOUND", "message": f"Agent task '{task_id}' not found."},
        )
    return task


@router.get(
    "/{task_id}/steps",
    response_model=List[AgentStepResponse],
    summary="List steps for an agent task",
)
async def get_task_steps(
    task_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Retrieve ordered execution steps for a task."""
    repo = AgentTaskRepository(db)
    steps = await repo.list_steps_by_task(task_id)
    return steps
