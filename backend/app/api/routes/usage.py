"""Usage tracking and cost control API routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime, timezone, timedelta
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.middleware import get_current_user
from backend.app.db.database import get_db
from backend.app.db.models import TaskUsageDB, OrchestratedTaskDB
from backend.app.core.logging import logger

router = APIRouter(prefix="/usage", tags=["Usage"])


@router.get("/summary")
async def get_usage_summary(
    days: int = 30,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get usage summary for current user."""
    user_id = current_user["user_id"]
    since = datetime.now(tz=timezone.utc) - timedelta(days=days)

    result = await db.execute(
        select(
            func.sum(TaskUsageDB.model_calls).label("total_model_calls"),
            func.sum(TaskUsageDB.tool_calls).label("total_tool_calls"),
            func.sum(TaskUsageDB.execution_seconds).label("total_execution_seconds"),
            func.count(TaskUsageDB.id).label("total_tasks"),
        )
        .join(OrchestratedTaskDB, TaskUsageDB.orchestrated_task_id == OrchestratedTaskDB.id)
        .where(OrchestratedTaskDB.user_id == user_id)
        .where(TaskUsageDB.created_at >= since)
    )
    row = result.one()

    return {
        "period_days": days,
        "total_model_calls": row.total_model_calls or 0,
        "total_tool_calls": row.total_tool_calls or 0,
        "total_execution_seconds": round(row.total_execution_seconds or 0, 2),
        "total_tasks": row.total_tasks or 0,
    }


@router.get("/tasks")
async def get_task_usage(
    limit: int = 50,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get recent task usage for current user."""
    user_id = current_user["user_id"]

    result = await db.execute(
        select(TaskUsageDB, OrchestratedTaskDB)
        .join(OrchestratedTaskDB, TaskUsageDB.orchestrated_task_id == OrchestratedTaskDB.id)
        .where(OrchestratedTaskDB.user_id == user_id)
        .order_by(TaskUsageDB.created_at.desc())
        .limit(limit)
    )
    rows = result.all()

    return [
        {
            "task_id": orch.id,
            "model_calls": usage.model_calls,
            "tool_calls": usage.tool_calls,
            "execution_seconds": round(usage.execution_seconds, 2),
            "created_at": usage.created_at.isoformat() if usage.created_at else None,
        }
        for usage, orch in rows
    ]
