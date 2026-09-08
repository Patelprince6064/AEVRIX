"""API routes for Phase 20 Scheduler & Automation Engine."""
import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from backend.app.db.database import get_db
from backend.app.auth.middleware import get_current_user
from backend.app.scheduler.engine import get_scheduler_engine
from backend.app.scheduler.parser import ScheduleParser
from backend.app.scheduler.models import (
    ScheduledTaskCreate, ScheduledTaskUpdate,
    ScheduledTaskResponse, ScheduledTaskListResponse,
    TaskExecutionResponse, TaskExecutionListResponse,
)
from backend.app.core.logging import logger

router = APIRouter(prefix="/scheduled-tasks", tags=["scheduler"])


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Create a scheduled task",
)
async def create_scheduled_task(
    body: ScheduledTaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    try:
        task = await engine.create_task(
            user_id=current_user["user_id"],
            name=body.name,
            prompt=body.prompt,
            schedule_config=body.schedule.model_dump(),
            timezone_str=body.timezone,
            description=body.description or "",
            workflow_id=body.workflow_id,
            skill_id=body.skill_id,
            agent_type=body.agent_type,
            max_runs=body.max_runs,
            max_retries=body.max_retries,
            timeout_seconds=body.timeout_seconds,
            expires_at=body.expires_at,
        )
        return task
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Failed to create scheduled task: %s", e)
        raise HTTPException(status_code=500, detail="Failed to create scheduled task")


@router.post(
    "/parse",
    summary="Parse natural language schedule",
)
async def parse_schedule(
    body: dict,
    current_user: dict = Depends(get_current_user),
):
    text = body.get("text", "")
    timezone_str = body.get("timezone", "UTC")
    parsed = ScheduleParser.parse_natural_language(text, timezone_str)
    if not parsed:
        return {"parsed": None, "message": "Could not parse schedule from text"}
    valid, msg = ScheduleParser.validate_schedule(parsed)
    return {"parsed": parsed, "valid": valid, "validation_message": msg}


@router.get(
    "/",
    summary="List scheduled tasks",
)
async def list_scheduled_tasks(
    status_filter: Optional[str] = Query(None, alias="status"),
    enabled: Optional[bool] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    tasks, total = await engine.list_tasks(
        user_id=current_user["user_id"],
        status=status_filter,
        enabled=enabled,
        limit=limit,
        offset=offset,
    )
    return ScheduledTaskListResponse(tasks=tasks, total=total)


@router.get(
    "/health",
    summary="Scheduler health check",
)
async def scheduler_health(
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    health = await engine.get_health()
    return health


@router.get(
    "/{task_id}",
    summary="Get a scheduled task",
)
async def get_scheduled_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    task = await engine.get_task(task_id, current_user["user_id"])
    if not task:
        raise HTTPException(status_code=404, detail="Scheduled task not found")
    return task


@router.patch(
    "/{task_id}",
    summary="Update a scheduled task",
)
async def update_scheduled_task(
    task_id: str,
    body: ScheduledTaskUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    updates = body.model_dump(exclude_unset=True)
    if "schedule" in updates and updates["schedule"] is not None:
        updates["schedule_json"] = json.dumps(updates.pop("schedule"))
    task = await engine.update_task(task_id, current_user["user_id"], **updates)
    if not task:
        raise HTTPException(status_code=404, detail="Scheduled task not found")
    return task


@router.post(
    "/{task_id}/pause",
    summary="Pause a scheduled task",
)
async def pause_scheduled_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    task = await engine.pause_task(task_id, current_user["user_id"])
    if not task:
        raise HTTPException(status_code=404, detail="Scheduled task not found")
    return task


@router.post(
    "/{task_id}/resume",
    summary="Resume a scheduled task",
)
async def resume_scheduled_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    task = await engine.resume_task(task_id, current_user["user_id"])
    if not task:
        raise HTTPException(status_code=404, detail="Scheduled task not found")
    return task


@router.post(
    "/{task_id}/cancel",
    summary="Cancel a scheduled task",
)
async def cancel_scheduled_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    task = await engine.cancel_task(task_id, current_user["user_id"])
    if not task:
        raise HTTPException(status_code=404, detail="Scheduled task not found")
    return task


@router.post(
    "/{task_id}/run-now",
    summary="Manually trigger a scheduled task",
)
async def run_scheduled_task_now(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    result = await engine.run_now(task_id, current_user["user_id"])
    if not result:
        raise HTTPException(status_code=404, detail="Scheduled task not found or already running")
    return result


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a scheduled task",
)
async def delete_scheduled_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    deleted = await engine.delete_task(task_id, current_user["user_id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Scheduled task not found")


@router.get(
    "/{task_id}/executions",
    summary="Get execution history for a task",
)
async def get_task_executions(
    task_id: str,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_scheduler_engine()
    executions, total = await engine.get_executions(
        task_id, current_user["user_id"], limit=limit, offset=offset
    )
    return TaskExecutionListResponse(executions=executions, total=total)
