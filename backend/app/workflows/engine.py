"""Central WorkflowEngine class — orchestrates workflow lifecycle, DAG execution, scheduling and recovery."""
import asyncio
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, AsyncIterator

from backend.app.workflows.definition import (
    WorkflowDefinition, WorkflowStatus, ExecutionStatus, TriggerType,
    ScheduleFrequency, WorkflowStep, StepType, StepStatus, WORKFLOW_TRANSITIONS,
)
from backend.app.workflows.state import WorkflowStateManager
from backend.app.workflows.triggers import TriggerEngine
from backend.app.workflows.conditions import ConditionEngine
from backend.app.workflows.execution import WorkflowExecutionManager, WorkflowContext, StepResult
from backend.app.workflows.recovery import RecoveryManager
from backend.app.workflows.validator import WorkflowValidator
from backend.app.workflows.dag import DAGValidator
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


class WorkflowEngineEvent:
    """Event emitted during workflow execution for real-time streaming."""

    def __init__(self, event_type: str, data: Optional[Dict[str, Any]] = None):
        self.type = event_type
        self.data = data or {}
        self.timestamp = datetime.now(tz=timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.type,
            "timestamp": self.timestamp.isoformat(),
            **self.data,
        }

    def to_sse(self) -> str:
        return f"data: {json.dumps(self.to_dict())}\n\n"


class WorkflowEngine:
    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.state_manager = WorkflowStateManager()
        self.trigger_engine = TriggerEngine(self.settings)
        self.condition_engine = ConditionEngine(self.settings)
        self.execution_manager = WorkflowExecutionManager(self.settings)
        self.recovery_manager = RecoveryManager(self.settings)
        self.validator = WorkflowValidator(self.settings)
        self.dag_validator = DAGValidator(max_depth=50)
        self._running_workflows: Dict[str, asyncio.Task] = {}
        self._poll_task: Optional[asyncio.Task] = None
        self._event_subscribers: Dict[str, List] = {}

    # ------------------------------------------------------------------
    # Event streaming
    # ------------------------------------------------------------------

    def subscribe_events(self, execution_id: str, callback) -> None:
        if execution_id not in self._event_subscribers:
            self._event_subscribers[execution_id] = []
        self._event_subscribers[execution_id].append(callback)
        self.execution_manager.register_event_callback(
            "workflow_started", lambda et, d, eid=execution_id: self._forward_event(eid, et, d)
        )
        self.execution_manager.register_event_callback(
            "workflow_step_started", lambda et, d, eid=execution_id: self._forward_event(eid, et, d)
        )
        self.execution_manager.register_event_callback(
            "workflow_step_completed", lambda et, d, eid=execution_id: self._forward_event(eid, et, d)
        )
        self.execution_manager.register_event_callback(
            "workflow_step_failed", lambda et, d, eid=execution_id: self._forward_event(eid, et, d)
        )
        self.execution_manager.register_event_callback(
            "workflow_step_retrying", lambda et, d, eid=execution_id: self._forward_event(eid, et, d)
        )

    def unsubscribe_events(self, execution_id: str) -> None:
        self._event_subscribers.pop(execution_id, None)

    async def _forward_event(self, execution_id: str, event_type: str, data: Dict[str, Any]) -> None:
        event = WorkflowEngineEvent(event_type, data)
        for cb in self._event_subscribers.get(execution_id, []):
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(event)
                else:
                    cb(event)
            except Exception as e:
                logger.warning("Event forward error: %s", e)

    async def stream_events(self, execution_id: str) -> AsyncIterator[WorkflowEngineEvent]:
        queue: asyncio.Queue = asyncio.Queue()

        async def _on_event(event: WorkflowEngineEvent):
            await queue.put(event)

        self.subscribe_events(execution_id, _on_event)
        try:
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30.0)
                    if event.type == "workflow_completed" or event.type == "workflow_failed":
                        yield event
                        break
                    yield event
                except asyncio.TimeoutError:
                    yield WorkflowEngineEvent("heartbeat", {"execution_id": execution_id})
        finally:
            self.unsubscribe_events(execution_id)

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def start(self) -> None:
        logger.info("WorkflowEngine starting")
        self._poll_task = asyncio.create_task(self._poll_loop())
        logger.info("WorkflowEngine started")

    async def stop(self) -> None:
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
        errors = self.validator.validate_definition(definition)
        if errors:
            raise ValueError(f"Workflow validation failed: {'; '.join(errors)}")

        dag_errors = self.dag_validator.validate(definition)
        if dag_errors:
            raise ValueError(f"DAG validation failed: {'; '.join(dag_errors)}")

        definition.user_id = user_id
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
        existing = await self.state_manager.get_workflow(workflow_id)
        if existing is None:
            raise ValueError(f"Workflow {workflow_id} not found")

        if existing.status == WorkflowStatus.RUNNING:
            raise ValueError("Cannot update a workflow that is currently running")

        errors = self.validator.validate_definition(definition)
        if errors:
            raise ValueError(f"Workflow validation failed: {'; '.join(errors)}")

        dag_errors = self.dag_validator.validate(definition)
        if dag_errors:
            raise ValueError(f"DAG validation failed: {'; '.join(dag_errors)}")

        definition.id = workflow_id
        definition.user_id = user_id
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

    async def run_workflow_now(
        self,
        workflow_id: str,
        user_id: str,
        trigger_type: str = "manual",
        workflow_input: Optional[Dict[str, Any]] = None,
    ) -> str:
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
            "input": workflow_input or {},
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
            "Workflow %s queued for execution (execution %s)", workflow_id, execution_id,
        )

        task = asyncio.create_task(self.execute_workflow(execution_id))
        self._running_workflows[workflow_id] = task
        task.add_done_callback(lambda _t, wf_id=workflow_id: self._running_workflows.pop(wf_id, None))

        return execution_id

    async def execute_workflow(self, execution_id: str) -> Dict[str, Any]:
        execution = await self.state_manager.get_execution(execution_id)
        if execution is None:
            raise ValueError(f"Execution {execution_id} not found")

        workflow = await self.state_manager.get_workflow(execution["workflow_id"])
        if workflow is None:
            raise ValueError(f"Workflow {execution['workflow_id']} not found")

        execution["status"] = ExecutionStatus.RUNNING.value
        execution["started_at"] = datetime.now(tz=timezone.utc).isoformat()
        await self.state_manager.save_execution(execution)

        wf_context = WorkflowContext(
            workflow_id=workflow.id,
            execution_id=execution_id,
            user_id=workflow.user_id or "unknown",
            workflow_input=execution.get("input", {}),
        )

        result: Dict[str, Any] = {
            "execution_id": execution_id,
            "workflow_id": workflow.id,
            "status": ExecutionStatus.COMPLETED.value,
            "step_results": {},
            "error": None,
            "started_at": execution["started_at"],
            "completed_at": None,
        }

        try:
            dag_result = await self.execution_manager.execute_dag(
                workflow=workflow,
                execution_id=execution_id,
                context=wf_context,
            )

            result["step_results"] = dag_result.get("steps", {})
            result["completed_steps"] = dag_result.get("completed", 0)
            result["failed_steps"] = dag_result.get("failed", 0)
            result["skipped_steps"] = dag_result.get("skipped", 0)
            result["total_duration_seconds"] = dag_result.get("total_duration_seconds", 0)

            if dag_result.get("status") == "completed":
                result["status"] = ExecutionStatus.COMPLETED.value
                execution["status"] = ExecutionStatus.COMPLETED.value
            else:
                result["status"] = ExecutionStatus.FAILED.value
                execution["status"] = ExecutionStatus.FAILED.value
                result["error"] = "One or more steps failed"

            result["completed_at"] = datetime.now(tz=timezone.utc).isoformat()
            execution["completed_at"] = result["completed_at"]
            execution["step_results"] = result["step_results"]
            await self.state_manager.save_execution(execution)
            await self._audit_log("workflow.execution.completed", workflow.id, execution_id, result)

            if workflow.notification_on_complete:
                await self._send_notification(workflow, "completed", execution_id, result)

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
                await self._send_notification(workflow, "failed", execution_id, result)

        return result

    async def retry_workflow(self, execution_id: str) -> bool:
        execution = await self.state_manager.get_execution(execution_id)
        if execution is None:
            raise ValueError(f"Execution {execution_id} not found")

        workflow = await self.state_manager.get_workflow(execution["workflow_id"])
        if workflow is None:
            raise ValueError(f"Workflow {execution['workflow_id']} not found")

        retry_count = execution.get("retry_count", 0)
        if retry_count >= workflow.max_retries:
            logger.warning("Cannot retry execution %s — max retries reached", execution_id)
            return False

        now = datetime.now(tz=timezone.utc)
        new_execution = {
            "id": str(uuid.uuid4()),
            "workflow_id": workflow.id,
            "workflow_version": workflow.version,
            "trigger_type": "retry",
            "status": ExecutionStatus.RETRYING.value,
            "input": execution.get("input", {}),
            "current_step_index": 0,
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

        task = asyncio.create_task(self.execute_workflow(new_execution["id"]))
        self._running_workflows[workflow.id] = task
        task.add_done_callback(lambda _t, wf_id=workflow.id: self._running_workflows.pop(wf_id, None))
        return True

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    async def get_workflow(self, workflow_id: str) -> Optional[WorkflowDefinition]:
        return await self.state_manager.get_workflow(workflow_id)

    async def list_workflows(self, user_id: str, status: Optional[str] = None) -> List[WorkflowDefinition]:
        return await self.state_manager.list_workflows(user_id=user_id, status=status)

    async def get_execution(self, execution_id: str) -> Optional[Dict[str, Any]]:
        return await self.state_manager.get_execution(execution_id)

    async def list_executions(self, workflow_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        return await self.state_manager.list_executions(workflow_id=workflow_id, limit=limit)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def validate_workflow(self, workflow: WorkflowDefinition) -> List[str]:
        errors = self.validator.validate_definition(workflow)
        dag_errors = self.dag_validator.validate(workflow)
        errors.extend(dag_errors)
        return errors

    def get_execution_order(self, workflow: WorkflowDefinition) -> List[List[str]]:
        return workflow.get_execution_order()

    # ------------------------------------------------------------------
    # Background scheduler
    # ------------------------------------------------------------------

    async def _poll_loop(self) -> None:
        logger.info("Poll loop started (interval=%.1fs)", self.settings.SCHEDULER_POLL_INTERVAL)
        while True:
            try:
                await asyncio.sleep(self.settings.SCHEDULER_POLL_INTERVAL)

                due_workflows = await self.state_manager.get_due_workflows(datetime.now(tz=timezone.utc))
                for wf in due_workflows:
                    if wf.id in self._running_workflows:
                        continue
                    handle = await self._handle_missed_schedule(wf)
                    if handle == "run":
                        try:
                            await self.run_workflow_now(wf.id, user_id="scheduler", trigger_type="schedule")
                        except Exception as exc:
                            logger.error("Scheduler failed to run workflow %s: %s", wf.id, exc)

                condition_workflows = await self.state_manager.list_workflows(status=WorkflowStatus.ACTIVE.value)
                for wf in condition_workflows:
                    if wf.trigger.type == TriggerType.CONDITION and wf.id not in self._running_workflows:
                        condition_met = await self.condition_engine.check_conditions(wf.conditions)
                        if condition_met:
                            try:
                                await self.run_workflow_now(wf.id, user_id="scheduler", trigger_type="condition")
                            except Exception as exc:
                                logger.error("Condition trigger failed for %s: %s", wf.id, exc)

            except asyncio.CancelledError:
                logger.info("Poll loop cancelled")
                break
            except Exception as exc:
                logger.error("Poll loop error: %s", exc)
                await asyncio.sleep(5.0)

    async def _handle_missed_schedule(self, workflow: WorkflowDefinition) -> str:
        policy = self.settings.MISSED_SCHEDULE_POLICY
        if policy == "skip":
            return "skipped"
        if policy == "catch_up":
            return "run"
        if policy == "run_once":
            recent = await self.state_manager.list_executions(workflow_id=workflow.id, limit=1)
            if recent:
                last = recent[0]
                last_started = last.get("started_at")
                if last_started:
                    last_dt = datetime.fromisoformat(last_started)
                    now = datetime.now(tz=timezone.utc)
                    diff = (now - last_dt).total_seconds()
                    if diff < self.settings.SCHEDULER_POLL_INTERVAL * 2:
                        return "skipped"
            return "run"
        return "skipped"

    # ------------------------------------------------------------------
    # Duplication
    # ------------------------------------------------------------------

    async def duplicate_workflow(self, workflow_id: str, user_id: str) -> Optional[WorkflowDefinition]:
        source = await self.state_manager.get_workflow(workflow_id)
        if source is None:
            return None

        now = datetime.now(tz=timezone.utc)
        new_id = str(uuid.uuid4())

        copied = WorkflowDefinition(
            id=new_id,
            name=source.name + "(copy)",
            description=source.description,
            user_id=user_id,
            trigger=source.trigger,
            conditions=list(source.conditions),
            steps=[WorkflowStep(**s.to_dict()) for s in source.steps],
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
        await self._audit_log("workflow.duplicated", new_id, user_id, {"source_id": workflow_id})
        return copied

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _audit_log(self, action: str, workflow_id: str, user_id: str, extra: Optional[Dict[str, Any]] = None) -> None:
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
        self, workflow: WorkflowDefinition, event: str, execution_id: str, result: Dict[str, Any],
    ) -> None:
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
        except Exception as exc:
            logger.error("Failed to send notification for %s: %s", workflow.id, exc)
