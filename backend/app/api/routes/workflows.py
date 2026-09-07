"""API routes for Phase 15 workflow management with user isolation and auth."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
import json

from backend.app.db.database import get_db
from backend.app.auth.middleware import get_current_user
from backend.app.workflows.engine import WorkflowEngine, WorkflowEngineEvent
from backend.app.workflows.definition import (
    WorkflowDefinition,
    TriggerConfig,
    ConditionConfig,
    WorkflowStep,
    WorkflowPermissions,
    TriggerType,
    StepType,
    FailurePolicy,
    RetryPolicy,
)
from backend.app.workflows.manager import get_workflow_engine
from backend.app.workflows.templates import WorkflowTemplates
from backend.app.core.logging import logger

router = APIRouter(tags=["workflows"])


def _ensure_user_workflow(workflow: WorkflowDefinition, user_id: str) -> None:
    if workflow.user_id and workflow.user_id != user_id:
        raise HTTPException(status_code=403, detail="Access denied to this workflow")


def _parse_step(s: dict) -> WorkflowStep:
    known = {
        "step_id", "step_type", "agent_type", "task_description",
        "tool_name", "tool_config", "transform_config", "condition_config",
        "parallel_steps", "output_config", "wait_config",
        "dependencies", "input_mapping", "output_mapping",
        "retry_policy", "failure_policy", "timeout_seconds",
        "tool_permissions", "requires_approval", "on_failure", "condition",
    }
    filtered = {k: v for k, v in s.items() if k in known}
    if "step_type" in filtered and isinstance(filtered["step_type"], str):
        filtered["step_type"] = StepType(filtered["step_type"])
    if "failure_policy" in filtered and isinstance(filtered["failure_policy"], str):
        filtered["failure_policy"] = FailurePolicy(filtered["failure_policy"])
    if "retry_policy" in filtered and isinstance(filtered["retry_policy"], dict):
        filtered["retry_policy"] = RetryPolicy.from_dict(filtered["retry_policy"])
    return WorkflowStep(**filtered)


# ------------------------------------------------------------------
# 1. POST / - Create workflow
# ------------------------------------------------------------------
@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new workflow",
)
async def create_workflow(
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    try:
        definition = WorkflowDefinition(
            name=body.get("name", ""),
            description=body.get("description", ""),
            user_id=current_user["user_id"],
            trigger=TriggerConfig.from_dict(body["trigger"]) if body.get("trigger") else TriggerConfig(type=TriggerType.MANUAL),
            conditions=[ConditionConfig.from_dict(c) for c in body.get("conditions", [])],
            steps=[_parse_step(s) for s in body.get("steps", [])],
            permissions=WorkflowPermissions.from_dict(body["permissions"]) if body.get("permissions") else WorkflowPermissions(),
            notification_on_complete=body.get("notification_on_complete", True),
            notification_on_failure=body.get("notification_on_failure", True),
            max_retries=body.get("max_retries", 3),
            timeout_seconds=body.get("timeout_seconds", 3600.0),
        )
    except (KeyError, ValueError) as e:
        raise HTTPException(status_code=422, detail=f"Invalid workflow definition: {e}")

    try:
        created = await engine.create_workflow(definition, user_id=current_user["user_id"])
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
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    try:
        workflows = await engine.list_workflows(user_id=current_user["user_id"], status=status_filter)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list workflows: {e}")

    return {"workflows": [w.to_dict() for w in workflows]}


# ------------------------------------------------------------------
# 3. GET /templates - List available workflow templates
# ------------------------------------------------------------------
@router.get(
    "/templates",
    summary="List available workflow templates",
)
async def list_workflow_templates():
    return {"templates": WorkflowTemplates.list_templates()}


# ------------------------------------------------------------------
# 4. POST /templates/{template_id} - Create workflow from template
# ------------------------------------------------------------------
@router.post(
    "/templates/{template_id}",
    status_code=status.HTTP_201_CREATED,
    summary="Create a workflow from a template",
)
async def create_from_template(
    template_id: str,
    body: dict = {},
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    definition = WorkflowTemplates.create_from_template(
        template_id=template_id,
        user_id=current_user["user_id"],
        overrides=body,
    )
    if definition is None:
        raise HTTPException(status_code=404, detail=f"Template '{template_id}' not found")

    try:
        created = await engine.create_workflow(definition, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return created.to_dict()


# ------------------------------------------------------------------
# 5. GET /{workflow_id} - Get workflow detail
# ------------------------------------------------------------------
@router.get(
    "/{workflow_id}",
    summary="Get workflow detail",
)
async def get_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(workflow, current_user["user_id"])
    return workflow.to_dict()


# ------------------------------------------------------------------
# 6. PATCH /{workflow_id} - Update workflow
# ------------------------------------------------------------------
@router.patch(
    "/{workflow_id}",
    summary="Update workflow definition",
)
async def update_workflow(
    workflow_id: str,
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    existing = await engine.get_workflow(workflow_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(existing, current_user["user_id"])

    try:
        definition = WorkflowDefinition(
            id=workflow_id,
            name=body.get("name", existing.name),
            description=body.get("description", existing.description),
            user_id=current_user["user_id"],
            trigger=TriggerConfig.from_dict(body["trigger"]) if body.get("trigger") else existing.trigger,
            conditions=[ConditionConfig.from_dict(c) for c in body.get("conditions", [c.to_dict() for c in existing.conditions])],
            steps=[_parse_step(s) for s in body.get("steps", [s.to_dict() for s in existing.steps])],
            permissions=WorkflowPermissions.from_dict(body["permissions"]) if body.get("permissions") else existing.permissions,
            notification_on_complete=body.get("notification_on_complete", existing.notification_on_complete),
            notification_on_failure=body.get("notification_on_failure", existing.notification_on_failure),
            max_retries=body.get("max_retries", existing.max_retries),
            timeout_seconds=body.get("timeout_seconds", existing.timeout_seconds),
        )
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Invalid update payload: {e}")

    try:
        updated = await engine.update_workflow(workflow_id, definition, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return updated.to_dict()


# ------------------------------------------------------------------
# 7. DELETE /{workflow_id} - Delete workflow
# ------------------------------------------------------------------
@router.delete(
    "/{workflow_id}",
    summary="Delete a workflow",
)
async def delete_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    existing = await engine.get_workflow(workflow_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(existing, current_user["user_id"])

    try:
        await engine.delete_workflow(workflow_id, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"deleted": True}


# ------------------------------------------------------------------
# 8. POST /{workflow_id}/activate - Activate workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/activate",
    summary="Activate a workflow",
)
async def activate_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    existing = await engine.get_workflow(workflow_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(existing, current_user["user_id"])

    try:
        activated = await engine.activate_workflow(workflow_id, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return activated.to_dict()


# ------------------------------------------------------------------
# 9. POST /{workflow_id}/pause - Pause workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/pause",
    summary="Pause an active workflow",
)
async def pause_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    existing = await engine.get_workflow(workflow_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(existing, current_user["user_id"])

    try:
        paused = await engine.pause_workflow(workflow_id, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return paused.to_dict()


# ------------------------------------------------------------------
# 10. POST /{workflow_id}/resume - Resume paused workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/resume",
    summary="Resume a paused workflow",
)
async def resume_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    existing = await engine.get_workflow(workflow_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(existing, current_user["user_id"])

    try:
        resumed = await engine.resume_workflow(workflow_id, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return resumed.to_dict()


# ------------------------------------------------------------------
# 11. POST /{workflow_id}/cancel - Cancel workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/cancel",
    summary="Cancel a running workflow",
)
async def cancel_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    existing = await engine.get_workflow(workflow_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(existing, current_user["user_id"])

    try:
        cancelled = await engine.cancel_workflow(workflow_id, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return cancelled.to_dict()


# ------------------------------------------------------------------
# 12. POST /{workflow_id}/run - Manual run now
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/run",
    status_code=status.HTTP_202_ACCEPTED,
    summary="Trigger an immediate workflow execution",
)
async def run_workflow(
    workflow_id: str,
    body: dict = {},
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    existing = await engine.get_workflow(workflow_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(existing, current_user["user_id"])

    try:
        execution_id = await engine.run_workflow_now(
            workflow_id,
            user_id=current_user["user_id"],
            workflow_input=body.get("input", {}),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"execution_id": execution_id, "workflow_id": workflow_id, "status": "queued"}


# ------------------------------------------------------------------
# 13. GET /{workflow_id}/executions - List executions
# ------------------------------------------------------------------
@router.get(
    "/{workflow_id}/executions",
    summary="List execution history for a workflow",
)
async def list_executions(
    workflow_id: str,
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(workflow, current_user["user_id"])

    executions = await engine.list_executions(workflow_id, limit=limit)
    return {"executions": executions}


# ------------------------------------------------------------------
# 14. GET /{workflow_id}/executions/{execution_id} - Get execution detail
# ------------------------------------------------------------------
@router.get(
    "/{workflow_id}/executions/{execution_id}",
    summary="Get execution detail with step results",
)
async def get_execution(
    workflow_id: str,
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(workflow, current_user["user_id"])

    execution = await engine.get_execution(execution_id)
    if execution is None:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' not found")
    if execution.get("workflow_id") != workflow_id:
        raise HTTPException(status_code=404, detail="Execution does not belong to this workflow")

    return execution


# ------------------------------------------------------------------
# 15. POST /{workflow_id}/executions/{execution_id}/pause - Pause execution
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/executions/{execution_id}/pause",
    summary="Pause a running workflow execution",
)
async def pause_execution(
    workflow_id: str,
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(workflow, current_user["user_id"])

    execution = await engine.get_execution(execution_id)
    if execution is None:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' not found")

    try:
        paused = await engine.pause_workflow(workflow_id, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"execution_id": execution_id, "status": "paused"}


# ------------------------------------------------------------------
# 16. POST /{workflow_id}/executions/{execution_id}/resume - Resume execution
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/executions/{execution_id}/resume",
    summary="Resume a paused workflow execution",
)
async def resume_execution(
    workflow_id: str,
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(workflow, current_user["user_id"])

    execution = await engine.get_execution(execution_id)
    if execution is None:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' not found")

    try:
        resumed = await engine.resume_workflow(workflow_id, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"execution_id": execution_id, "status": "resumed"}


# ------------------------------------------------------------------
# 17. POST /{workflow_id}/executions/{execution_id}/cancel - Cancel execution
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/executions/{execution_id}/cancel",
    summary="Cancel a workflow execution",
)
async def cancel_execution(
    workflow_id: str,
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(workflow, current_user["user_id"])

    execution = await engine.get_execution(execution_id)
    if execution is None:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' not found")

    try:
        cancelled = await engine.cancel_workflow(workflow_id, user_id=current_user["user_id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {"execution_id": execution_id, "status": "cancelled"}


# ------------------------------------------------------------------
# 18. GET /{workflow_id}/executions/{execution_id}/stream - SSE stream
# ------------------------------------------------------------------
@router.get(
    "/{workflow_id}/executions/{execution_id}/stream",
    summary="Stream workflow execution events via SSE",
)
async def stream_execution(
    workflow_id: str,
    execution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(workflow, current_user["user_id"])

    execution = await engine.get_execution(execution_id)
    if execution is None:
        raise HTTPException(status_code=404, detail=f"Execution '{execution_id}' not found")

    async def event_generator():
        async for event in engine.stream_events(execution_id):
            yield event.to_sse()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ------------------------------------------------------------------
# 19. POST /{workflow_id}/test - Test run (dry run)
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/test",
    summary="Test a workflow without executing side effects",
)
async def test_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(workflow, current_user["user_id"])

    validation_errors = engine.validate_workflow(workflow)
    execution_order = engine.get_execution_order(workflow)

    steps_preview = []
    for step in workflow.steps:
        entry = {
            "step_id": step.step_id,
            "step_type": step.step_type.value,
            "agent_type": step.agent_type,
            "task_description": step.task_description,
            "dependencies": step.dependencies,
            "would_execute": True,
            "failure_policy": step.failure_policy.value,
            "requires_approval": step.requires_approval,
            "timeout_seconds": step.timeout_seconds,
        }
        steps_preview.append(entry)

    return {
        "workflow_id": workflow_id,
        "workflow_name": workflow.name,
        "valid": len(validation_errors) == 0,
        "validation_errors": validation_errors,
        "step_count": len(workflow.steps),
        "steps": steps_preview,
        "execution_order": execution_order,
        "trigger_type": workflow.trigger.type.value,
        "message": "Dry run completed — no steps were executed",
    }


# ------------------------------------------------------------------
# 20. POST /{workflow_id}/duplicate - Duplicate workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/duplicate",
    status_code=status.HTTP_201_CREATED,
    summary="Duplicate an existing workflow",
)
async def duplicate_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    existing = await engine.get_workflow(workflow_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(existing, current_user["user_id"])

    try:
        duplicate = await engine.duplicate_workflow(workflow_id, user_id=current_user["user_id"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if duplicate is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")

    return duplicate.to_dict()


# ------------------------------------------------------------------
# 21. POST /{workflow_id}/validate - Validate workflow
# ------------------------------------------------------------------
@router.post(
    "/{workflow_id}/validate",
    summary="Validate a workflow definition",
)
async def validate_workflow(
    workflow_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    workflow = await engine.get_workflow(workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail=f"Workflow '{workflow_id}' not found")
    _ensure_user_workflow(workflow, current_user["user_id"])

    errors = engine.validate_workflow(workflow)
    execution_order = engine.get_execution_order(workflow)

    return {
        "workflow_id": workflow_id,
        "valid": len(errors) == 0,
        "errors": errors,
        "execution_order": execution_order,
        "step_count": len(workflow.steps),
    }


# ------------------------------------------------------------------
# 22. GET /upcoming - Get upcoming scheduled runs
# ------------------------------------------------------------------
@router.get(
    "/upcoming",
    summary="List workflows with upcoming scheduled runs",
)
async def get_upcoming_runs(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()
    try:
        workflows = await engine.list_workflows(user_id=current_user["user_id"], status="active")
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
    return {"upcoming": upcoming}


# ------------------------------------------------------------------
# 23. GET /status - Scheduler status
# ------------------------------------------------------------------
@router.get(
    "/status",
    summary="Get scheduler health and status",
)
async def get_scheduler_status(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    engine = get_workflow_engine()

    try:
        all_workflows = await engine.list_workflows(user_id=current_user["user_id"])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {e}")

    status_counts = {}
    for wf in all_workflows:
        s = wf.status.value
        status_counts[s] = status_counts.get(s, 0) + 1

    return {
        "healthy": True,
        "poll_loop_running": engine._poll_task is not None and not engine._poll_task.done(),
        "running_executions": len(engine._running_workflows),
        "workflow_status_counts": status_counts,
        "total_workflows": len(all_workflows),
        "active_scheduled": status_counts.get("active", 0),
    }
