"""Central WorkflowEngine class — orchestrates workflow lifecycle, scheduling, execution and recovery."""
import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, AsyncIterator

from backend.app.workflows.definition import (
    WorkflowDefinition, WorkflowStatus, ExecutionStatus, TriggerType, ScheduleFrequency, WORKFLOW_TRANSITIONS
)
from backend.app.workflows.state import WorkflowStateManager
from backend.app.workflows.triggers import TriggerEngine
from backend.app.workflows.conditions import ConditionEngine
from backend.app.workflows.execution import WorkflowExecutionManager
from backend.app.workflows.recovery import RecoveryManager
from backend.app.workflows.validator import WorkflowValidator
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


class WorkflowEngine:
    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.state_manager = WorkflowStateManager()
        self.trigger_engine = TriggerEngine(self.settings)
        self.condition_engine = ConditionEngine(self.settings)
        self.execution_manager = WorkflowExecutionManager(self.settings)
        self.recovery_manager = RecoveryManager(self.settings)
        self.validator = WorkflowValidator(self.settings)
        self._running_workflows: Dict[str, asyncio.Task] = {}
        self._poll_task: Optional[asyncio.Task] = None

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        """Start the background polling loop for scheduler-driven workflows."""
        logger.info("WorkflowEngine starting — launching scheduler poll loop")
        self._poll_task = asyncio.create_task(self._poll_loop())
        logger.info("WorkflowEngine started")

    async def stop(self) -> None:
        """Stop background polling and cancel any running workflow tasks gracefully."""
        logger.info("WorkflowEngine stopping")
        if self._poll_task is not None:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
            self._poll_task = None

        for wf_id, task in list(self._running_workflows.items()):
            logger.info("Cancelling running workflow %s", wf_id)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        self._running_workflows.clear()
        logger.info("WorkflowEngine stopped")

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------

    async def create_workflow(self, definition: WorkflowDefinition, user_id: str) -> WorkflowDefinition:
        """Validate, persist a new workflow in DRAFT status and create an audit log entry."""
        errors = self.validator.validate(definition)
        if errors:
            raise ValueError(f"Workflow validation failed: {'; '.join(errors)}")

        definition.status = WorkflowStatus.DRAFT
        now = datetime.now(tz=timezone.utc)
        definition.created_at = now
        definition.updated_at = now
        definition.version = 1

        await self.state_manager.save_workflow(definition)
        await self._audit_log("workflow.created", definition.id, user_id, {"name": definition.name})
        logger.info("Workflow %s created by %s", definition.id, user_id)
        return definition

    async def update_workflow(self, workflow_id: str, definition: WorkflowDefinition, user_id: str) -> WorkflowDefinition:
        """Validate, bump version and persist an updated workflow definition."""
        existing = await self.state_manager.get_workflow(workflow_id)
        if existing is None:
            raise ValueError(f"Workflow {workflow_id} not found")

        if existing.status == WorkflowStatus.RUNNING:
            raise ValueError("Cannot update a workflow that is currently running")

        errors = self.validator.validate(definition)
        if errors:
            raise ValueError(f"Workflow validation failed: {'; '.join(errors)}")

        definition.id = workflow_id
        definition.version = existing.version + 1
        definition.updated_at = datetime.now(tz=timezone.utc)
        definition.created_at = existing.created_at
        definition.status = existing.status

        await self.state_manager.save_workflow(definition)
        await self._audit_log(
            "workflow.updated", workflow_id, user_id,
            {"version": definition.version, "name": definition.name}
        )
        logger.info("Workflow %s updated to v%d by %s", workflow_id, definition.version, user_id)
        return definition

    async def delete_workflow(self, workflow_id: str, user_id: str) -> bool:
        """Cancel a running workflow if active, delete it and create an audit log entry."""
        existing = await self.state_manager.get_workflow(workflow_id)
        if existing is None:
            raise ValueError(f"Workflow {workflow_id} not found")

        if existing.status == WorkflowStatus.RUNNING:
            await self.cancel_workflow(workflow_id, user_id)

        await self.state_manager.delete_workflow(workflow_id)
        await self._audit_log("workflow.deleted", workflow_id, user_id)
        logger.info("Workflow %s deleted by %s", workflow_id, user_id)
        return True

    # ------------------------------------------------------------------
    # State transitions
    # ------------------------------------------------------------------

    async def activate_workflow(self, workflow_id: str, user_id: str) -> WorkflowDefinition:
        """Validate transition from draft/paused to active, compute next_run_at from trigger."""
        workflow = await self.state_manager.get_workflow(workflow_id)
        if workflow is None:
            raise ValueError(f"Workflow {workflow_id} not found")

        current = workflow.status.value
        allowed = WORKFLOW_TRANSITIONS.get(current, [])
        if WorkflowStatus.ACTIVE.value not in allowed:
            raise ValueError(
                f"Cannot transition from '{current}' to '{WorkflowStatus.ACTIVE.value}'. "
                f"Allowed transitions: {allowed}"
            )

        workflow.status = WorkflowStatus.ACTIVE
        workflow.updated_at = datetime.now(tz=timezone.utc)

        if workflow.trigger.type == TriggerType.SCHEDULE:
            workflow.next_run_at = self.trigger_engine.calculate_next_run(workflow.trigger, datetime.now(tz=timezone.utc))

        await self.state_manager.save_workflow(workflow)
        await self._audit_log("workflow.activated", workflow_id, user_id)
        logger.info("Workflow %s activated by %s", workflow_id, user_id)
        return workflow

    async def pause_workflow(self, workflow_id: str, user_id: str) -> WorkflowDefinition:
        """Validate transition, cancel any running execution and pause the workflow."""
        workflow = await self.state_manager.get_workflow(workflow_id)
        if workflow is None:
            raise ValueError(f"Workflow {workflow_id} not found")

        current = workflow.status.value
        allowed = WORKFLOW_TRANSITIONS.get(current, [])
        if WorkflowStatus.PAUSED.value not in allowed:
            raise ValueError(
                f"Cannot transition from '{current}' to '{WorkflowStatus.PAUSED.value}'. "
                f"Allowed transitions: {allowed}"
            )

        if workflow_id in self._running_workflows:
            task = self._running_workflows.pop(workflow_id)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        workflow.status = WorkflowStatus.PAUSED
        workflow.updated_at = datetime.now(tz=timezone.utc)
        await self.state_manager.save_workflow(workflow)
        await self._audit_log("workflow.paused", workflow_id, user_id)
        logger.info("Workflow %s paused by %s", workflow_id, user_id)
        return workflow

    async def resume_workflow(self, workflow_id: str, user_id: str) -> WorkflowDefinition:
        """Resume a paused workflow — transition paused -> active and recalculate next_run."""
        workflow = await self.state_manager.get_workflow(workflow_id)
        if workflow is None:
            raise ValueError(f"Workflow {workflow_id} not found")

        current = workflow.status.value
        allowed = WORKFLOW_TRANSITIONS.get(current, [])
        if WorkflowStatus.ACTIVE.value not in allowed:
            raise ValueError(
                f"Cannot transition from '{current}' to '{WorkflowStatus.ACTIVE.value}'. "
                f"Allowed transitions: {allowed}"
            )

        workflow.status = WorkflowStatus.ACTIVE
        workflow.updated_at = datetime.now(tz=timezone.utc)

        if workflow.trigger.type == TriggerType.SCHEDULE:
            workflow.next_run_at = self.trigger_engine.calculate_next_run(workflow.trigger, datetime.now(tz=timezone.utc))

        await self.state_manager.save_workflow(workflow)
        await self._audit_log("workflow.resumed", workflow_id, user_id)
        logger.info("Workflow %s resumed by %s", workflow_id, user_id)
        return workflow

    async def cancel_workflow(self, workflow_id: str, user_id: str) -> WorkflowDefinition:
        """Cancel a workflow — stop running task and transition to cancelled."""
        workflow = await self.state_manager.get_workflow(workflow_id)
        if workflow is None:
            raise ValueError(f"Workflow {workflow_id} not found")

        current = workflow.status.value
        allowed = WORKFLOW_TRANSITIONS.get(current, [])
        if WorkflowStatus.CANCELLED.value not in allowed:
            raise ValueError(
                f"Cannot transition from '{current}' to '{WorkflowStatus.CANCELLED.value}'. "
                f"Allowed transitions: {allowed}"
            )

        if workflow_id in self._running_workflows:
            task = self._running_workflows.pop(workflow_id)
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        workflow.status = WorkflowStatus.CANCELLED
        workflow.updated_at = datetime.now(tz=timezone.utc)
        await self.state_manager.save_workflow(workflow)
        await self._audit_log("workflow.cancelled", workflow_id, user_id)
        logger.info("Workflow %s cancelled by %s", workflow_id, user_id)
        return workflow

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    async def run_workflow_now(self, workflow_id: str, user_id: str, trigger_type: str = "manual") -> str:
        """Queue an immediate execution for the given workflow. Returns execution_id."""
        workflow = await self.state_manager.get_workflow(workflow_id)
        if workflow is None:
            raise ValueError(f"Workflow {workflow_id} not found")

        if workflow_id in self._running_workflows:
            raise ValueError(
                f"Workflow {workflow_id} is already running. "
                "Wait for the current execution to finish or cancel it first."
            )

        execution_id = str(uuid.uuid4())
        now = datetime.now(tz=timezone.utc)
        execution = {
            "id": execution_id,
            "workflow_id": workflow_id,
            "workflow_version": workflow.version,
            "trigger_type": trigger_type,
            "status": ExecutionStatus.QUEUED.value,
            "current_step_index": 0,
            "step_results": [],
            "error": None,
            "started_at": None,
            "completed_at": None,
            "retry_count": 0,
            "checkpoints": [],
            "created_at": now.isoformat(),
        }
        await self.state_manager.save_execution(execution)
        await self._audit_log(
            "workflow.execution.queued", workflow_id, user_id,
            {"execution_id": execution_id, "trigger_type": trigger_type}
        )
        logger.info(
            "Workflow %s queued for immediate execution (execution %s, trigger=%s)",
            workflow_id, execution_id, trigger_type,
        )

        task = asyncio.create_task(self.execute_workflow(execution_id))
        self._running_workflows[workflow_id] = task
        task.add_done_callback(lambda _t, wf_id=workflow_id: self._running_workflows.pop(wf_id, None))

        return execution_id

    async def execute_workflow(self, execution_id: str) -> Dict[str, Any]:
        """Run a workflow execution end-to-end. Returns the result dictionary."""
        execution = await self.state_manager.get_execution(execution_id)
        if execution is None:
            raise ValueError(f"Execution {execution_id} not found")

        workflow = await self.state_manager.get_workflow(execution["workflow_id"])
        if workflow is None:
            raise ValueError(f"Workflow {execution['workflow_id']} not found")

        execution["status"] = ExecutionStatus.RUNNING.value
        execution["started_at"] = datetime.now(tz=timezone.utc).isoformat()
        await self.state_manager.save_execution(execution)

        steps = workflow.steps
        current_index = execution.get("current_step_index", 0)
        result: Dict[str, Any] = {
            "execution_id": execution_id,
            "workflow_id": workflow.id,
            "status": ExecutionStatus.COMPLETED.value,
            "step_results": execution.get("step_results", []),
            "error": None,
            "started_at": execution["started_at"],
            "completed_at": None,
        }

        try:
            while current_index < len(steps):
                step = steps[current_index]
                execution["current_step_index"] = current_index
                execution["checkpoints"].append({
                    "step_index": current_index,
                    "step_id": step.step_id,
                    "timestamp": datetime.now(tz=timezone.utc).isoformat(),
                })

                step_result = await self.execution_manager.execute_step(
                    workflow=workflow,
                    step=step,
                    execution_id=execution_id,
                    context=execution,
                )

                result["step_results"].append(step_result)
                execution["step_results"] = result["step_results"]

                if step_result.get("success"):
                    current_index += 1
                else:
                    action = step.on_failure
                    if action == "fail":
                        raise RuntimeError(f"Step '{step.step_id}' failed: {step_result.get('error', 'unknown')}")
                    elif action == "skip":
                        logger.warning("Skipping failed step '%s' due to on_failure=skip", step.step_id)
                        current_index += 1
                    elif action == "retry":
                        retry_exec = await self.execution_manager.execute_step(
                            workflow=workflow,
                            step=step,
                            execution_id=execution_id,
                            context=execution,
                        )
                        if retry_exec.get("success"):
                            current_index += 1
                        else:
                            raise RuntimeError(f"Step '{step.step_id}' failed after retry: {retry_exec.get('error', 'unknown')}")

                await self.state_manager.save_execution(execution)

            result["status"] = ExecutionStatus.COMPLETED.value
            result["completed_at"] = datetime.now(tz=timezone.utc).isoformat()
            execution["status"] = ExecutionStatus.COMPLETED.value
            execution["completed_at"] = result["completed_at"]
            await self.state_manager.save_execution(execution)
            await self._audit_log("workflow.execution.completed", workflow.id, execution_id, result)

            if workflow.notification_on_complete:
                await self._send_notification(
                    workflow=workflow,
                    event="completed",
                    execution_id=execution_id,
                    result=result,
                )

        except asyncio.CancelledError:
            result["status"] = ExecutionStatus.CANCELLED.value
            execution["status"] = ExecutionStatus.CANCELLED.value
            execution["completed_at"] = datetime.now(tz=timezone.utc).isoformat()
            result["completed_at"] = execution["completed_at"]
            await self.state_manager.save_execution(execution)
            await self._audit_log("workflow.execution.cancelled", workflow.id, execution_id, result)
            logger.info("Workflow execution %s cancelled", execution_id)

        except Exception as exc:
            result["status"] = ExecutionStatus.FAILED.value
            result["error"] = str(exc)
            execution["status"] = ExecutionStatus.FAILED.value
            execution["error"] = str(exc)
            execution["completed_at"] = datetime.now(tz=timezone.utc).isoformat()
            result["completed_at"] = execution["completed_at"]
            await self.state_manager.save_execution(execution)
            await self._audit_log("workflow.execution.failed", workflow.id, execution_id, result)
            logger.error("Workflow execution %s failed: %s", execution_id, exc)

            try:
                await self.recovery_manager.attempt_recovery(
                    workflow=workflow, execution_id=execution_id, error=exc
                )
            except Exception as rec_err:
                logger.error("Recovery failed for execution %s: %s", execution_id, rec_err)

            if workflow.notification_on_failure:
                await self._send_notification(
                    workflow=workflow,
                    event="failed",
                    execution_id=execution_id,
                    result=result,
                )

        return result

    async def retry_workflow(self, execution_id: str) -> bool:
        """Create a new execution from the last checkpoint if retries remain."""
        execution = await self.state_manager.get_execution(execution_id)
        if execution is None:
            raise ValueError(f"Execution {execution_id} not found")

        workflow = await self.state_manager.get_workflow(execution["workflow_id"])
        if workflow is None:
            raise ValueError(f"Workflow {execution['workflow_id']} not found")

        retry_count = execution.get("retry_count", 0)
        if retry_count >= workflow.max_retries:
            logger.warning(
                "Cannot retry execution %s — retry count %d >= max_retries %d",
                execution_id, retry_count, workflow.max_retries,
            )
            return False

        checkpoints = execution.get("checkpoints", [])
        checkpoint_index = 0
        if checkpoints:
            checkpoint_index = checkpoints[-1].get("step_index", 0)

        now = datetime.now(tz=timezone.utc)
        new_execution = {
            "id": str(uuid.uuid4()),
            "workflow_id": workflow.id,
            "workflow_version": workflow.version,
            "trigger_type": "retry",
            "status": ExecutionStatus.RETRYING.value,
            "current_step_index": checkpoint_index,
            "step_results": [],
            "error": None,
            "started_at": None,
            "completed_at": None,
            "retry_count": retry_count + 1,
            "checkpoints": [],
            "created_at": now.isoformat(),
        }
        await self.state_manager.save_execution(new_execution)
        await self._audit_log(
            "workflow.execution.retried", workflow.id, execution_id,
            {"new_execution_id": new_execution["id"], "retry_count": retry_count + 1}
        )
        logger.info(
            "Retrying execution %s as %s (retry %d/%d)",
            execution_id, new_execution["id"], retry_count + 1, workflow.max_retries,
        )

        task = asyncio.create_task(self.execute_workflow(new_execution["id"]))
        self._running_workflows[workflow.id] = task
        task.add_done_callback(lambda _t, wf_id=workflow.id: self._running_workflows.pop(wf_id, None))
        return True

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    async def get_workflow(self, workflow_id: str) -> Optional[WorkflowDefinition]:
        """Return a workflow definition by id or None."""
        return await self.state_manager.get_workflow(workflow_id)

    async def list_workflows(self, user_id: str, status: Optional[str] = None) -> List[WorkflowDefinition]:
        """List workflows owned by user, optionally filtered by status."""
        return await self.state_manager.list_workflows(user_id=user_id, status=status)

    async def get_execution(self, execution_id: str) -> Optional[Dict[str, Any]]:
        """Return a single execution record or None."""
        return await self.state_manager.get_execution(execution_id)

    async def list_executions(self, workflow_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """List the most recent executions for a workflow."""
        return await self.state_manager.list_executions(workflow_id=workflow_id, limit=limit)

    # ------------------------------------------------------------------
    # Background scheduler
    # ------------------------------------------------------------------

    async def _poll_loop(self) -> None:
        """Background loop that checks for due workflows and condition triggers every poll interval."""
        logger.info("Poll loop started (interval=%.1fs)", self.settings.SCHEDULER_POLL_INTERVAL)
        while True:
            try:
                await asyncio.sleep(self.settings.SCHEDULER_POLL_INTERVAL)

                due_workflows = await self.state_manager.get_due_workflows(datetime.now(tz=timezone.utc))
                for wf in due_workflows:
                    if wf.id in self._running_workflows:
                        logger.debug("Skipping due workflow %s — already running", wf.id)
                        continue

                    handle = await self._handle_missed_schedule(wf)
                    if handle == "run":
                        try:
                            await self.run_workflow_now(wf.id, user_id="scheduler", trigger_type="schedule")
                        except Exception as exc:
                            logger.error("Scheduler failed to run workflow %s: %s", wf.id, exc)
                    else:
                        logger.info("Skipped workflow %s (%s)", wf.id, handle)

                condition_workflows = await self.state_manager.list_workflows(status=WorkflowStatus.ACTIVE.value)
                for wf in condition_workflows:
                    if wf.trigger.type == TriggerType.CONDITION and wf.id not in self._running_workflows:
                        condition_met = await self.condition_engine.check_conditions(wf.conditions)
                        if condition_met:
                            try:
                                await self.run_workflow_now(wf.id, user_id="scheduler", trigger_type="condition")
                            except Exception as exc:
                                logger.error("Condition trigger failed for workflow %s: %s", wf.id, exc)

                stale_executions = await self.recovery_manager.check_stale_executions()
                for stale in stale_executions:
                    logger.warning("Recovering stale execution %s", stale.get("id", "unknown"))
                    await self.recovery_manager.attempt_recovery(
                        workflow=await self.get_workflow(stale["workflow_id"]),
                        execution_id=stale["id"],
                        error=RuntimeError("Execution exceeded heartbeat timeout"),
                    )

            except asyncio.CancelledError:
                logger.info("Poll loop cancelled")
                break
            except Exception as exc:
                logger.error("Poll loop error: %s", exc)
                await asyncio.sleep(5.0)

    async def _handle_missed_schedule(self, workflow: WorkflowDefinition) -> str:
        """Decide what to do with a workflow whose schedule window was missed."""
        policy = self.settings.MISSED_SCHEDULE_POLICY
        logger.debug(
            "Evaluating missed schedule for workflow %s (policy=%s)", workflow.id, policy
        )

        if policy == "skip":
            return "skipped"

        if policy == "catch_up":
            return "run"

        if policy == "run_once":
            recent_executions = await self.state_manager.list_executions(workflow_id=workflow.id, limit=1)
            if recent_executions:
                last = recent_executions[0]
                last_started = last.get("started_at")
                if last_started is not None:
                    last_dt = datetime.fromisoformat(last_started)
                    now = datetime.now(tz=timezone.utc)
                    # If last execution was within the last poll interval, skip
                    diff = (now - last_dt).total_seconds()
                    if diff < self.settings.SCHEDULER_POLL_INTERVAL * 2:
                        return "skipped"
            return "run"

        return "skipped"

    # ------------------------------------------------------------------
    # Duplication
    # ------------------------------------------------------------------

    async def duplicate_workflow(self, workflow_id: str, user_id: str) -> Optional[WorkflowDefinition]:
        """Create a copy of the workflow with a new id, name+'(copy)' and DRAFT status."""
        source = await self.state_manager.get_workflow(workflow_id)
        if source is None:
            logger.warning("Cannot duplicate — workflow %s not found", workflow_id)
            return None

        now = datetime.now(tz=timezone.utc)
        new_id = str(uuid.uuid4())

        copied = WorkflowDefinition(
            id=new_id,
            name=source.name + "(copy)",
            description=source.description,
            trigger=source.trigger,
            conditions=list(source.conditions),
            steps=list(source.steps),
            permissions=source.permissions,
            notification_on_complete=source.notification_on_complete,
            notification_on_failure=source.notification_on_failure,
            max_retries=source.max_retries,
            timeout_seconds=source.timeout_seconds,
            version=1,
            created_at=now,
            updated_at=now,
        )

        copied.status = WorkflowStatus.DRAFT
        await self.state_manager.save_workflow(copied)
        await self._audit_log(
            "workflow.duplicated", new_id, user_id,
            {"source_id": workflow_id, "name": copied.name}
        )
        logger.info("Workflow %s duplicated as %s by %s", workflow_id, new_id, user_id)
        return copied

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _audit_log(self, action: str, workflow_id: str, user_id: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """Persist an audit log entry."""
        entry = {
            "action": action,
            "workflow_id": workflow_id,
            "user_id": user_id,
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        }
        if extra is not None:
            entry.update(extra)
        await self.state_manager.save_audit_log(entry)

    async def _send_notification(
        self,
        workflow: WorkflowDefinition,
        event: str,
        execution_id: str,
        result: Dict[str, Any],
    ) -> None:
        """Dispatch a notification for workflow completion or failure."""
        notification = {
            "workflow_id": workflow.id,
            "workflow_name": workflow.name,
            "event": event,
            "execution_id": execution_id,
            "status": result.get("status"),
            "error": result.get("error"),
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        }
        try:
            await self.state_manager.save_notification(notification)
            logger.info(
                "Notification sent for workflow %s (event=%s, execution=%s)",
                workflow.id, event, execution_id,
            )
        except Exception as exc:
            logger.error("Failed to send notification for workflow %s: %s", workflow.id, exc)
