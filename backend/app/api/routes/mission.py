"""API routes for Phase 21 Long-Running Autonomous Agent Engine."""
import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from backend.app.db.database import get_db
from backend.app.auth.middleware import get_current_user
from backend.app.mission.service import get_mission_service
from backend.app.mission.events import get_mission_event_bus
from backend.app.mission.planner import MissionPlanner
from backend.app.schemas.mission import (
    MissionCreateRequest,
    MissionUpdateRequest,
    MissionResponse,
    MissionDetailResponse,
    MissionListResponse,
    MissionStatsResponse,
    MissionTaskResponse,
    MissionExecutionResponse,
    MissionEventResponse,
    MissionCheckpointResponse,
    MissionPlanPreviewResponse,
)
from backend.app.core.logging import logger

router = APIRouter(prefix="/missions", tags=["missions"])


def _mission_to_response(mission) -> MissionResponse:
    return MissionResponse(
        id=mission.id,
        user_id=mission.user_id,
        title=mission.title,
        objective=mission.objective,
        description=mission.description or "",
        status=mission.status,
        priority=mission.priority,
        plan_version=mission.plan_version,
        current_step=mission.current_step,
        total_steps=mission.total_steps,
        progress=mission.progress,
        created_at=mission.created_at,
        started_at=mission.started_at,
        updated_at=mission.updated_at,
        completed_at=mission.completed_at,
        paused_at=mission.paused_at,
        failed_at=mission.failed_at,
        cancelled_at=mission.cancelled_at,
        deadline=mission.deadline,
        max_runtime=mission.max_runtime,
        max_steps=mission.max_steps,
        max_tool_calls=mission.max_tool_calls,
        max_model_calls=mission.max_model_calls,
        total_tool_calls=mission.total_tool_calls,
        total_model_calls=mission.total_model_calls,
        total_subagents=mission.total_subagents,
        replan_count=mission.replan_count,
        retry_count=mission.retry_count,
        error=mission.error,
        summary=json.loads(mission.summary_json or "{}"),
    )


@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new mission",
)
async def create_mission(
    body: MissionCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        mission = await service.create_mission(
            db=db,
            user_id=current_user["user_id"],
            objective=body.objective,
            title=body.title or "",
            description=body.description or "",
            priority=body.priority,
            deadline=body.deadline,
            max_runtime=body.max_runtime,
            max_steps=body.max_steps,
            max_tool_calls=body.max_tool_calls,
            metadata=body.metadata,
        )
        return _mission_to_response(mission)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Failed to create mission: %s", e)
        raise HTTPException(status_code=500, detail="Failed to create mission")


@router.get(
    "/",
    summary="List missions",
)
async def list_missions(
    status_filter: Optional[str] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    missions, total = await service.list_missions(
        db=db,
        user_id=current_user["user_id"],
        status=status_filter,
        limit=limit,
        offset=offset,
    )
    return MissionListResponse(
        missions=[_mission_to_response(m) for m in missions],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/stats",
    summary="Get mission statistics",
)
async def get_mission_stats(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    stats = await service.get_mission_stats(db, current_user["user_id"])
    return MissionStatsResponse(**stats)


@router.get(
    "/stream/{mission_id}",
    summary="Stream mission events via SSE",
)
async def stream_mission_events(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    mission = await service.get_mission(db, mission_id, current_user["user_id"])
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    event_bus = get_mission_event_bus()

    async def event_generator():
        queue = __import__("asyncio").Queue()

        async def on_event(sse_data: str):
            await queue.put(sse_data)

        event_bus.subscribe(mission_id, on_event)
        try:
            while True:
                try:
                    data = await __import__("asyncio").wait_for(queue.get(), timeout=30.0)
                    yield data
                except __import__("asyncio").TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            event_bus.unsubscribe(mission_id, on_event)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get(
    "/{mission_id}",
    summary="Get mission details",
)
async def get_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    mission = await service.get_mission(db, mission_id, current_user["user_id"])
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    tasks = await service.get_mission_tasks(db, mission_id, current_user["user_id"])
    events = await service.get_mission_events(db, mission_id, current_user["user_id"], limit=20)

    plan = json.loads(mission.plan_json or "{}")

    return MissionDetailResponse(
        **_mission_to_response(mission).model_dump(),
        tasks=[
            MissionTaskResponse(
                id=t.id,
                step_number=t.step_number,
                title=t.title,
                description=t.description or "",
                status=t.status,
                assigned_agent=t.assigned_agent,
                assigned_skill=t.assigned_skill,
                dependencies=json.loads(t.dependencies_json or "[]"),
                verification_status=t.verification_status,
                retry_count=t.retry_count,
                error=t.error,
                created_at=t.created_at,
                started_at=t.started_at,
                completed_at=t.completed_at,
            )
            for t in tasks
        ],
        recent_events=[
            MissionEventResponse(
                id=e.id,
                mission_id=e.mission_id,
                task_id=e.task_id,
                event_type=e.event_type,
                data=json.loads(e.data_json or "{}"),
                created_at=e.created_at,
            )
            for e in events
        ],
        plan=plan,
    )


@router.patch(
    "/{mission_id}",
    summary="Update mission",
)
async def update_mission(
    mission_id: str,
    body: MissionUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    mission = await service.get_mission(db, mission_id, current_user["user_id"])
    if not mission:
        raise HTTPException(status_code=404, detail="Mission not found")

    updates = body.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(mission, key, value)

    return _mission_to_response(mission)


@router.post(
    "/{mission_id}/plan",
    summary="Create plan for a mission",
)
async def plan_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        mission = await service.plan_mission(db, mission_id, current_user["user_id"])
        return _mission_to_response(mission)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/{mission_id}/run",
    summary="Start mission execution",
)
async def run_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        mission = await service.run_mission(db, mission_id, current_user["user_id"])
        return _mission_to_response(mission)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/{mission_id}/pause",
    summary="Pause a mission",
)
async def pause_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        mission = await service.pause_mission(db, mission_id, current_user["user_id"])
        return _mission_to_response(mission)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/{mission_id}/resume",
    summary="Resume a paused mission",
)
async def resume_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        mission = await service.resume_mission(db, mission_id, current_user["user_id"])
        return _mission_to_response(mission)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post(
    "/{mission_id}/cancel",
    summary="Cancel a mission",
)
async def cancel_mission(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        mission = await service.cancel_mission(db, mission_id, current_user["user_id"])
        return _mission_to_response(mission)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/{mission_id}/tasks",
    summary="Get mission tasks",
)
async def get_mission_tasks(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        tasks = await service.get_mission_tasks(db, mission_id, current_user["user_id"])
        return [
            MissionTaskResponse(
                id=t.id,
                step_number=t.step_number,
                title=t.title,
                description=t.description or "",
                status=t.status,
                assigned_agent=t.assigned_agent,
                assigned_skill=t.assigned_skill,
                dependencies=json.loads(t.dependencies_json or "[]"),
                verification_status=t.verification_status,
                retry_count=t.retry_count,
                error=t.error,
                created_at=t.created_at,
                started_at=t.started_at,
                completed_at=t.completed_at,
            )
            for t in tasks
        ]
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get(
    "/{mission_id}/executions",
    summary="Get mission execution history",
)
async def get_mission_executions(
    mission_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        executions = await service.get_mission_executions(
            db, mission_id, current_user["user_id"], limit=limit, offset=offset
        )
        return [
            MissionExecutionResponse(
                id=e.id,
                mission_id=e.mission_id,
                task_id=e.task_id,
                attempt_number=e.attempt_number,
                status=e.status,
                tool_calls_used=e.tool_calls_used,
                model_calls_used=e.model_calls_used,
                duration_ms=e.duration_ms,
                error=e.error,
                created_at=e.created_at,
                started_at=e.started_at,
                completed_at=e.completed_at,
            )
            for e in executions
        ]
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get(
    "/{mission_id}/events",
    summary="Get mission event timeline",
)
async def get_mission_events(
    mission_id: str,
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        events = await service.get_mission_events(db, mission_id, current_user["user_id"], limit=limit)
        return [
            MissionEventResponse(
                id=e.id,
                mission_id=e.mission_id,
                task_id=e.task_id,
                event_type=e.event_type,
                data=json.loads(e.data_json or "{}"),
                created_at=e.created_at,
            )
            for e in events
        ]
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get(
    "/{mission_id}/checkpoints",
    summary="Get mission checkpoints",
)
async def get_mission_checkpoints(
    mission_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    service = get_mission_service()
    try:
        checkpoints = await service.get_mission_checkpoints(db, mission_id, current_user["user_id"])
        return [
            MissionCheckpointResponse(
                id=c.id,
                mission_id=c.mission_id,
                checkpoint_number=c.checkpoint_number,
                plan_version=c.plan_version,
                current_step=c.current_step,
                mission_status=c.mission_status,
                created_at=c.created_at,
            )
            for c in checkpoints
        ]
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post(
    "/preview-plan",
    summary="Preview a mission plan without creating a mission",
)
async def preview_plan(
    body: MissionCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    planner = MissionPlanner()
    plan = await planner.create_plan(
        objective=body.objective,
        description=body.description or "",
    )
    return MissionPlanPreviewResponse(
        tasks=plan.tasks,
        total_steps=len(plan.tasks),
        version=plan.version,
    )
