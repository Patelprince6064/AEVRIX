"""API routes for Phase 9 workflow management."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
import json

from backend.app.db.database import get_db
from backend.app.workflows.engine import WorkflowEngine
from backend.app.workflows.definition import (
    WorkflowDefinition,
    TriggerConfig,
    ConditionConfig,
    WorkflowStep,
    WorkflowPermissions,
    TriggerType,
)
from backend.app.workflows.manager import get_workflow_engine
from backend.app.notifications.service import NotificationService
from backend.app.schemas.orchestration import TaskCreateRequest
from backend.app.core.logging import logger

router = APIRouter(tags=["workflows"])


# ------------------------------------------------------------------
# 1. POST / - Create workflow
# ------------------------------------------------------------------
@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new workflow",
)
async def create_workflow(body: dict, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    try:
        definition = WorkflowDefinition(
            name=body.get("name", ""),
            description=body.get("description", ""),
            trigger=TriggerConfig.from_dict(body["trigger"]) if body.get("trigger") else TriggerConfig(type=TriggerType.MANUAL),
            conditions=[
                ConditionConfig.from_dict(c)
                for c in body.get("conditions", [])
            ],
            steps=[WorkflowStep.from_dict(s) for s in body.get("steps", [])],
            permissions=WorkflowPermissions.from_dict(body["permissions"]) if body.get("permissions") else WorkflowPermissions(),
            notification_on_complete=body.get("notification_on_complete", True),
            notification_on_failure=body.get("notification_on_failure", True),
            max_retries=body.get("max_retries", 3),
            timeout_seconds=body.get("timeout_seconds", 3600.0),
        )
    except KeyError as e:
        raise HTTPException(status_code=422, detail=f"Missing required field: {e}")
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid workflow definition: {e}")

    try:
        created = await engine.create_workflow(definition, user_id="default_user")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return created.to_dict()


# ------------------------------------------------------------------
# 2. GET / - List user workflows
# ------------------------------------------------------------------
@router.get(
    "/",
    summary="List workflows for the current user",
)
async def list_workflows(
    status_filter: Optional[str] = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
):
    engine = get_workflow_engine()
    try:
        workflows = await engine.list_workflows(user_id="default_user", status=status_filter)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list workflows: {e}")

    return [w.to_dict() for w in workflows]


# ------------------------------------------------------------------
# 3. GET /{workflow_id} - Get workflow detail
# ------------------------------------------------------------------
@router.get(
    "/{workflow_id}",
    summary="Get workflow detail",
)
async def get_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    return workflow.to_dict()


# ------------------------------------------------------------------
# 4. PATCH /{workflow_id} - Update workflow
# ------------------------------------------------------------------
@router.patch(
    "/{workflow_id}",
    summary="Update workflow definition",
)
async def update_workflow(workflow_id: str, body: dict, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    existing = await engine.get_workflow(workflow_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")

    try:
        definition = WorkflowDefinition(
            id=workflow_id,
            name=body.get("name", existing.name),
            description=body.get("description", existing.description),
            trigger=TriggerConfig.from_dict(body["trigger"]) if body.get("trigger") else existing.trigger,
            conditions=[
                ConditionConfig.from_dict(c)
                for c in body.get("conditions", [c.to_dict() for c in existing.conditions])
            ],
            steps=[WorkflowStep.from_dict(s) for s in body.get("steps", [s.to_dict() for s in existing.steps])],
            permissions=WorkflowPermissions.from_dict(body["permissions"]) if body.get("permissions") else existing.permissions,
            notification_on_complete=body.get("notification_on_complete", existing.notification_on_complete),
            notification_on_failure=body.get("notification_on_failure", existing.notification_on_failure),
            max_retries=body.get("max_retries", existing.max_retries),
            timeout_seconds=body.get("timeout_seconds", existing.timeout_seconds),
        )
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid update payload: {e}")

    try:
        updated = await engine.update_workflow(workflow_id, definition, user_id="default_user")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return updated.to_dict()


# ------------------------------------------------------------------
# 5. DELETE /{workflow_id} - Delete workflow
# ------------------------------------------------------------------
@router.delete(
    "/{workflow_id}",
    summary="Delete a workflow",
)
async def delete_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    try:
        await engine.delete_workflow(workflow_id, user_id="default_user")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return {"deleted": True}


# ------------------------------------------------------------------
# 6. POST /{workflow_id}/activate - Activate workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/activate",
    summary="Activate a workflow",
)
async def activate_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    try:
        activated = await engine.activate_workflow(workflow_id, user_id="default_user")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return activated.to_dict()


# ------------------------------------------------------------------
# 7. POST /{workflow_id}/pause - Pause workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/pause",
    summary="Pause an active workflow",
)
async def pause_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    try:
        paused = await engine.pause_workflow(workflow_id, user_id="default_user")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return paused.to_dict()


# ------------------------------------------------------------------
# 8. POST /{workflow_id}/resume - Resume paused workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/resume",
    summary="Resume a paused workflow",
)
async def resume_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    try:
        resumed = await engine.resume_workflow(workflow_id, user_id="default_user")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return resumed.to_dict()


# ------------------------------------------------------------------
# 9. POST /{workflow_id}/cancel - Cancel workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/cancel",
    summary="Cancel a running workflow",
)
async def cancel_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    try:
        cancelled = await engine.cancel_workflow(workflow_id, user_id="default_user")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return cancelled.to_dict()


# ------------------------------------------------------------------
# 10. POST /{workflow_id}/run - Manual run now
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/run",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger an immediate workflow execution",
)
async def run_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    try:
        execution_id = await engine.run_workflow_now(workflow_id, user_id="default_user")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"execution_id": execution_id, "workflow_id": workflow_id, "status": "queued"}


# ------------------------------------------------------------------
# 11. GET /{workflow_id}/executions - List executions
# ------------------------------------------------------------------
@router.get(
    "/{workflow_id}/executions",
    summary="List execution history for a workflow",
)
async def list_executions(
    workflow_id: str,
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")

    executions = await engine.list_executions(workflow_id, limit=limit)
    return executions


# ------------------------------------------------------------------
# 12. GET /{workflow_id}/executions/{execution_id} - Get execution detail
# ------------------------------------------------------------------
@router.get(
    "/{workflow_id}/executions/{execution_id}",
    summary="Get execution detail with step results",
)
async def get_execution(
    workflow_id: str,
    execution_id: str,
    db: AsyncSession = Depends(get_db),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")

    execution = await engine.get_execution(execution_id)
    if execution is None:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' not found")
    if execution.get("workflow_id") != workflow_id:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' does not belong to workflow '{workflow_id}'")

    return execution


# ------------------------------------------------------------------
# 13. POST /{workflow_id}/test - Test run (dry run)
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/test",
    summary="Test a workflow without executing side effects",
)
async def test_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")

    validation_errors = engine.validator.validate(workflow)

    steps_preview = []
    for step in workflow.steps:
        entry = {
            "step_id": step.step_id,
            "agent_type": step.agent_type,
            "task_description": step.task_description,
            "would_execute": True,
            "on_failure": step.on_failure,
            "requires_approval": step.requires_approval,
            "tool_permissions": step.tool_permissions,
        }
        steps_preview.append(entry)

    external_tools = {"external_publish", "email_send", "file_delete", "api_call"}
    permission_warnings = []
    for tool in workflow.permissions.allowed_tools:
        if tool in external_tools:
            permission_warnings.append(f"Tool '{tool}' is in allowed_tools — has external side effects")

    if workflow.trigger.type == TriggerType.CONDITION and not workflow.conditions:
        permission_warnings.append("Condition trigger set but no conditions defined")

    has_side_effects = any(step.requires_approval for step in workflow.steps) or any(
        t in external_tools for t in workflow.permissions.allowed_tools
    )

    return {
        "workflow_id": workflow_id,
        "workflow_name": workflow.name,
        "valid": len(validation_errors) == 0,
        "validation_errors": validation_errors,
        "step_count": len(workflow.steps),
        "steps": steps_preview,
        "trigger_type": workflow.trigger.type.value,
        "has_side_effects": has_side_effects,
        "permission_warnings": permission_warnings,
        "message": "Dry run completed — no steps were executed",
    }


# ------------------------------------------------------------------
# 14. POST /{workflow_id}/duplicate - Duplicate workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/duplicate",
    status_code=status.HTTP_201_CREATED,
    summary="Duplicate an existing workflow",
)
async def duplicate_workflow(workflow_id: str, db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    try:
        duplicate = await engine.duplicate_workflow(workflow_id, user_id="default_user")
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")

    if duplicate is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")

    return duplicate.to_dict()


# ------------------------------------------------------------------
# 15. GET /upcoming - Get upcoming scheduled runs
# ------------------------------------------------------------------
@router.get(
    "/upcoming",
    summary="List workflows with upcoming scheduled runs",
)
async def get_upcoming_runs(db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()
    try:
        workflows = await engine.list_workflows(user_id="default_user", status="active")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch upcoming runs: {e}")

    upcoming = []
    for wf in workflows:
        if wf.next_run_at is not None:
            upcoming.append({
                "workflow_id": wf.id,
                "workflow_name": wf.name,
                "next_run_at": wf.next_run_at.isoformat(),
                "trigger_type": wf.trigger.type.value,
                "status": wf.status.value,
            })

    upcoming.sort(key=lambda x: x["next_run_at"])
    return upcoming


# ------------------------------------------------------------------
# 16. GET /status - Scheduler status
# ------------------------------------------------------------------
@router.get(
    "/status",
    summary="Get scheduler health and status",
)
async def get_scheduler_status(db: AsyncSession = Depends(get_db)):
    engine = get_workflow_engine()

    try:
        all_workflows = await engine.list_workflows(user_id="default_user")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get scheduler status: {e}")

    status_counts = {}
    for wf in all_workflows:
        s = wf.status.value
        status_counts[s] = status_counts.get(s, 0) + 1

    active_count = status_counts.get("active", 0)
    running_count = len(engine._running_workflows)

    return {
        "healthy": True,
        "poll_loop_running": engine._poll_task is not None and not engine._poll_task.done(),
        "running_executions": running_count,
        "workflow_status_counts": status_counts,
        "total_workflows": len(all_workflows),
        "active_scheduled": active_count,
    }
