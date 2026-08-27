"""API routes for multi-agent orchestration task management."""
import json
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.agents.registry import AgentRegistry
from backend.app.db.database import get_db
from backend.app.db.repositories.orchestration_repo import OrchestrationRepository
from backend.app.orchestration.orchestrator import Orchestrator
from backend.app.schemas.orchestration import (
    ApprovalActionRequest,
    ApprovalResponse,
    CancelTaskResponse,
    SubTaskResponse,
    TaskCreateRequest,
    TaskDetailResponse,
    TaskStatusResponse,
    TaskTimelineEntry,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])

_global_cancellation: Dict[str, Any] = {}


def _sse(event_type: str, data: Dict[str, Any]) -> str:
    payload = {"type": event_type, **data}
    return f"data: {json.dumps(payload)}\n\n"


@router.post(
    "",
    status_code=status.HTTP_200_OK,
    summary="Create and execute a multi-agent orchestrated task",
)
async def create_task(
    data: TaskCreateRequest,
    stream: bool = Query(True),
    db: AsyncSession = Depends(get_db),
):
    if not data.message or not data.message.strip():
        raise HTTPException(
            status_code=422,
            detail={"code": "EMPTY_MESSAGE", "message": "Task message cannot be empty."},
        )

    repo = OrchestrationRepository(db)
    task_record = await repo.create_task(
        user_goal=data.message.strip(),
        user_id="default_user",
        conversation_id=data.conversation_id,
        priority=data.priority,
    )

    orchestrator = Orchestrator()

    async def _event_stream():
        subtask_ids = {}
        try:
            async for event in orchestrator.execute(
                user_goal=data.message.strip(),
                conversation_id=data.conversation_id,
                user_id="default_user",
            ):
                evt_dict = event.to_dict()
                evt_dict["task_id"] = task_record.id

                if event.type == "planning_completed":
                    graph_data = event.data.get("graph", {})
                    nodes = graph_data.get("nodes", {})
                    for node_id, node_data in nodes.items():
                        subtask = await repo.create_subtask(
                            orchestrated_task_id=task_record.id,
                            agent_type=node_data.get("agent_type", "general"),
                            task_description=node_data.get("task_description", ""),
                            priority=node_data.get("priority", "normal"),
                        )
                        subtask_ids[node_id] = subtask.id
                    await repo.update_task_status(task_record.id, status="running")

                elif event.type == "task_completed":
                    task_node_id = event.data.get("task_id", "")
                    if task_node_id in subtask_ids:
                        await repo.update_subtask_status(
                            subtask_ids[task_node_id],
                            status="completed",
                        )

                elif event.type == "task_failed":
                    task_node_id = event.data.get("task_id", "")
                    if task_node_id in subtask_ids:
                        await repo.update_subtask_status(
                            subtask_ids[task_node_id],
                            status="failed",
                            error=event.data.get("error", "Unknown error"),
                        )

                elif event.type == "orchestration_completed":
                    await repo.update_task_status(
                        task_record.id,
                        status="completed",
                        result_json=json.dumps(event.data),
                    )

                elif event.type == "orchestration_failed":
                    await repo.update_task_status(
                        task_record.id,
                        status="failed",
                        error=event.data.get("error", "Unknown error"),
                    )

                elif event.type == "orchestration_cancelled":
                    await repo.update_task_status(task_record.id, status="cancelled")

                yield _sse(event.type, evt_dict)

        except Exception as exc:
            await repo.update_task_status(task_record.id, status="failed", error=str(exc))
            yield _sse("error", {"task_id": task_record.id, "error": str(exc)})

    if stream:
        return StreamingResponse(
            _event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    results = []
    subtask_ids = {}
    async for event in orchestrator.execute(
        user_goal=data.message.strip(),
        conversation_id=data.conversation_id,
        user_id="default_user",
    ):
        evt_dict = event.to_dict()
        results.append(evt_dict)

        if event.type == "planning_completed":
            graph_data = event.data.get("graph", {})
            nodes = graph_data.get("nodes", {})
            for node_id, node_data in nodes.items():
                subtask = await repo.create_subtask(
                    orchestrated_task_id=task_record.id,
                    agent_type=node_data.get("agent_type", "general"),
                    task_description=node_data.get("task_description", ""),
                    priority=node_data.get("priority", "normal"),
                )
                subtask_ids[node_id] = subtask.id
            await repo.update_task_status(task_record.id, status="running")

        elif event.type == "task_completed":
            task_node_id = event.data.get("task_id", "")
            if task_node_id in subtask_ids:
                await repo.update_subtask_status(
                    subtask_ids[task_node_id],
                    status="completed",
                )

        elif event.type == "task_failed":
            task_node_id = event.data.get("task_id", "")
            if task_node_id in subtask_ids:
                await repo.update_subtask_status(
                    subtask_ids[task_node_id],
                    status="failed",
                    error=event.data.get("error", "Unknown error"),
                )

    final = results[-1] if results else {}
    await repo.update_task_status(
        task_record.id,
        status="completed" if final.get("type") == "orchestration_completed" else "failed",
        result_json=json.dumps(final),
    )
    task_record = await repo.get_task(task_record.id)
    return TaskDetailResponse.model_validate(task_record)


@router.get(
    "/{task_id}",
    summary="Get task details with subtasks",
)
async def get_task(task_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    task = await repo.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=404,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task '{task_id}' not found."},
        )
    subtasks = await repo.list_subtasks(task_id)
    return {
        "id": task.id,
        "user_goal": task.user_goal,
        "status": task.status,
        "priority": task.priority,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
        "subtasks": [
            {
                "id": s.id,
                "agent_type": s.agent_type,
                "task_description": s.task_description,
                "status": s.status,
                "priority": s.priority,
                "retry_count": s.retry_count,
                "error": s.error,
                "created_at": s.created_at.isoformat() if s.created_at else None,
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "completed_at": s.completed_at.isoformat() if s.completed_at else None,
            }
            for s in subtasks
        ],
    }


@router.get(
    "/{task_id}/status",
    summary="Get task status with progress",
)
async def get_task_status(task_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    task = await repo.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=404,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task '{task_id}' not found."},
        )
    subtasks = await repo.list_subtasks(task_id)
    total = len(subtasks)
    completed = sum(1 for s in subtasks if s.status == "completed")
    failed = sum(1 for s in subtasks if s.status == "failed")
    running = sum(1 for s in subtasks if s.status == "running")
    progress = (completed / total * 100) if total > 0 else 0.0

    return {
        "id": task.id,
        "status": task.status,
        "progress": round(progress, 1),
        "subtask_count": total,
        "completed_count": completed,
        "failed_count": failed,
        "running_count": running,
    }


@router.get(
    "/{task_id}/agents",
    summary="Get agent execution details",
)
async def get_task_agents(task_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    task = await repo.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=404,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task '{task_id}' not found."},
        )
    subtasks = await repo.list_subtasks(task_id)
    return [
        {
            "id": s.id,
            "agent_type": s.agent_type,
            "task_description": s.task_description,
            "status": s.status,
            "priority": s.priority,
            "retry_count": s.retry_count,
            "error": s.error,
        }
        for s in subtasks
    ]


@router.get(
    "/{task_id}/tree",
    summary="Get task dependency tree",
)
async def get_task_tree(task_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    task = await repo.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=404,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task '{task_id}' not found."},
        )
    subtasks = await repo.list_subtasks(task_id)
    return {
        "task_id": task.id,
        "status": task.status,
        "children": [
            {
                "id": s.id,
                "agent": s.agent_type,
                "status": s.status,
                "description": s.task_description[:100],
            }
            for s in subtasks
        ],
    }


@router.get(
    "/{task_id}/results",
    summary="Get aggregated task results",
)
async def get_task_results(task_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    task = await repo.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=404,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task '{task_id}' not found."},
        )
    subtasks = await repo.list_subtasks(task_id)
    results = []
    for s in subtasks:
        if s.outputs_json:
            try:
                results.append(json.loads(s.outputs_json))
            except (json.JSONDecodeError, TypeError):
                pass
    return {
        "task_id": task_id,
        "status": task.status,
        "result_json": task.result_json,
        "subtask_results": results,
    }


@router.get(
    "/{task_id}/timeline",
    summary="Get task timeline",
)
async def get_task_timeline(task_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    task = await repo.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=404,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task '{task_id}' not found."},
        )
    subtasks = await repo.list_subtasks(task_id)
    entries = []
    if task.created_at:
        entries.append({
            "timestamp": task.created_at.isoformat(),
            "event_type": "task_created",
            "description": f"Task created: {task.user_goal[:80]}",
        })
    if task.started_at:
        entries.append({
            "timestamp": task.started_at.isoformat(),
            "event_type": "task_started",
            "description": "Task execution started",
        })
    for s in subtasks:
        if s.started_at:
            entries.append({
                "timestamp": s.started_at.isoformat(),
                "event_type": "subtask_started",
                "description": f"{s.agent_type} agent started",
                "agent_type": s.agent_type,
            })
        if s.completed_at:
            evt = "subtask_completed" if s.status == "completed" else "subtask_failed"
            entries.append({
                "timestamp": s.completed_at.isoformat(),
                "event_type": evt,
                "description": f"{s.agent_type} agent {'completed' if s.status == 'completed' else 'failed'}",
                "agent_type": s.agent_type,
                "status": s.status,
            })
    if task.completed_at:
        entries.append({
            "timestamp": task.completed_at.isoformat(),
            "event_type": f"task_{task.status}",
            "description": f"Task {task.status}",
        })
    entries.sort(key=lambda e: e["timestamp"])
    return entries


@router.post(
    "/{task_id}/cancel",
    summary="Cancel a running orchestrated task",
)
async def cancel_task(task_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    task = await repo.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=404,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task '{task_id}' not found."},
        )
    if task.status in ("completed", "failed", "cancelled"):
        return {
            "task_id": task_id,
            "success": False,
            "message": f"Task is already in terminal status '{task.status}'.",
        }

    from backend.app.orchestration.cancellation import CancellationManager
    cancel_mgr = CancellationManager()
    cancel_mgr.cancel(task_id)

    await repo.update_task_status(task_id, status="cancelled", error="Cancelled by user request.")
    return {"task_id": task_id, "success": True, "message": "Task cancellation signal dispatched."}


@router.get(
    "/{task_id}/approvals",
    summary="Get pending approvals",
)
async def get_task_approvals(task_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    task = await repo.get_task(task_id)
    if not task:
        raise HTTPException(
            status_code=404,
            detail={"code": "TASK_NOT_FOUND", "message": f"Task '{task_id}' not found."},
        )
    approvals = await repo.list_pending_approvals(task_id)
    return [
        {
            "id": a.id,
            "task_id": a.orchestrated_task_id,
            "agent_type": a.agent_type,
            "action": a.action,
            "reason": a.reason,
            "risk_level": a.risk_level,
            "status": a.status,
            "created_at": a.created_at.isoformat() if a.created_at else None,
            "expires_at": a.expires_at.isoformat() if a.expires_at else None,
        }
        for a in approvals
    ]


@router.post(
    "/approvals/{approval_id}/approve",
    summary="Approve a pending action",
)
async def approve_action(approval_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    approval = await repo.get_approval(approval_id)
    if not approval:
        raise HTTPException(
            status_code=404,
            detail={"code": "APPROVAL_NOT_FOUND", "message": f"Approval '{approval_id}' not found."},
        )
    if approval.status != "pending":
        raise HTTPException(
            status_code=400,
            detail={"code": "APPROVAL_NOT_PENDING", "message": f"Approval is already '{approval.status}'."},
        )
    updated = await repo.update_approval_status(approval_id, status="approved")
    return {
        "id": updated.id,
        "status": updated.status,
        "resolved_at": updated.resolved_at.isoformat() if updated.resolved_at else None,
    }


@router.post(
    "/approvals/{approval_id}/reject",
    summary="Reject a pending action",
)
async def reject_action(approval_id: str, db: AsyncSession = Depends(get_db)):
    repo = OrchestrationRepository(db)
    approval = await repo.get_approval(approval_id)
    if not approval:
        raise HTTPException(
            status_code=404,
            detail={"code": "APPROVAL_NOT_FOUND", "message": f"Approval '{approval_id}' not found."},
        )
    if approval.status != "pending":
        raise HTTPException(
            status_code=400,
            detail={"code": "APPROVAL_NOT_PENDING", "message": f"Approval is already '{approval.status}'."},
        )
    updated = await repo.update_approval_status(approval_id, status="rejected")
    return {
        "id": updated.id,
        "status": updated.status,
        "resolved_at": updated.resolved_at.isoformat() if updated.resolved_at else None,
    }
