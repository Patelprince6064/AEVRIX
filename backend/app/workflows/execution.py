"""Workflow execution engine with DAG support, parallel execution, input/output mapping."""
import asyncio
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Set

from backend.app.workflows.definition import (
    WorkflowDefinition, WorkflowStep, StepType, StepStatus,
    ExecutionStatus, FailurePolicy, RetryPolicy,
)
from backend.app.workflows.dag import DAGExecutor, DAGValidator
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


# Safe template variable pattern: {{input.topic}}, {{step.research.result}}, etc.
_TEMPLATE_VAR_PATTERN = re.compile(r"\{\{([^}]+)\}\}")

# Allowed variable prefixes for safe resolution
_ALLOWED_PREFIXES = ("input.", "step.", "workflow.", "execution.")


def _resolve_template(template: str, context: Dict[str, Any]) -> str:
    """Safely resolve template variables in a string.

    Supports: {{input.topic}}, {{step.research.result}}, {{workflow.execution_id}}
    Does NOT execute arbitrary code.
    """
    if not template or "{{" not in template:
        return template

    def _replace(match: re.Match) -> str:
        var_path = match.group(1).strip()
        if not any(var_path.startswith(p) for p in _ALLOWED_PREFIXES):
            return match.group(0)
        value = _resolve_path(var_path, context)
        if value is None:
            return match.group(0)
        if isinstance(value, str):
            return value
        return json.dumps(value)

    return _TEMPLATE_VAR_PATTERN.sub(_replace, template)


def _resolve_path(path: str, context: Dict[str, Any]) -> Any:
    """Resolve a dotted path like 'step.research.result' against context."""
    parts = path.split(".")
    current: Any = context

    for part in parts:
        if isinstance(current, dict):
            current = current.get(part)
        elif isinstance(current, list) and part.isdigit():
            idx = int(part)
            current = current[idx] if 0 <= idx < len(current) else None
        else:
            return None
        if current is None:
            return None

    return current


def _resolve_mapping(
    mapping: Optional[Dict[str, str]], context: Dict[str, Any]
) -> Dict[str, Any]:
    """Resolve an input/output mapping against context."""
    if not mapping:
        return {}
    resolved = {}
    for key, template in mapping.items():
        resolved[key] = _resolve_template(template, context)
    return resolved


class StepResult:
    """Result of executing a single workflow step."""

    def __init__(
        self,
        step_id: str,
        status: str,
        output: Any = None,
        error: Optional[str] = None,
        duration_seconds: float = 0.0,
        attempt: int = 1,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.step_id = step_id
        self.status = status
        self.output = output
        self.error = error
        self.duration_seconds = duration_seconds
        self.attempt = attempt
        self.metadata = metadata or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "status": self.status,
            "output": self.output,
            "error": self.error,
            "duration_seconds": self.duration_seconds,
            "attempt": self.attempt,
            "metadata": self.metadata,
        }


class CheckpointManager:
    """Manages workflow execution checkpoints for recovery."""

    def __init__(self):
        self._checkpoints: Dict[str, List[Dict[str, Any]]] = {}

    def save_checkpoint(
        self, execution_id: str, step_index: int, state: Dict[str, Any]
    ) -> Dict[str, Any]:
        checkpoint = {
            "id": str(uuid.uuid4()),
            "execution_id": execution_id,
            "step_index": step_index,
            "state": state,
            "created_at": datetime.now(tz=timezone.utc).isoformat(),
        }
        if execution_id not in self._checkpoints:
            self._checkpoints[execution_id] = []
        self._checkpoints[execution_id].append(checkpoint)
        return checkpoint

    def get_last_checkpoint(self, execution_id: str) -> Optional[Dict[str, Any]]:
        checkpoints = self._checkpoints.get(execution_id, [])
        return checkpoints[-1] if checkpoints else None

    def get_checkpoint_at_step(
        self, execution_id: str, step_index: int
    ) -> Optional[Dict[str, Any]]:
        for cp in reversed(self._checkpoints.get(execution_id, [])):
            if cp["step_index"] == step_index:
                return cp
        return None

    def list_checkpoints(self, execution_id: str) -> List[Dict[str, Any]]:
        return self._checkpoints.get(execution_id, [])

    def get_completed_steps(self, execution_id: str) -> Set[str]:
        completed = set()
        for cp in self._checkpoints.get(execution_id, []):
            state = cp.get("state", {})
            if "completed_step" in state:
                completed.add(state["completed_step"])
        return completed


class WorkflowContext:
    """Controlled execution context for a workflow run."""

    def __init__(
        self,
        workflow_id: str,
        execution_id: str,
        user_id: str,
        workflow_input: Optional[Dict[str, Any]] = None,
    ):
        self.workflow_id = workflow_id
        self.execution_id = execution_id
        self.user_id = user_id
        self.input = workflow_input or {}
        self.step_results: Dict[str, Any] = {}
        self.artifacts: Dict[str, Any] = {}
        self.sources: List[Any] = []
        self.metadata: Dict[str, Any] = {}
        self.status: str = ExecutionStatus.RUNNING.value
        self.errors: List[str] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "workflow_id": self.workflow_id,
            "execution_id": self.execution_id,
            "user_id": self.user_id,
            "input": self.input,
            "step_results": self.step_results,
            "artifacts": self.artifacts,
            "sources": self.sources,
            "metadata": self.metadata,
            "status": self.status,
            "errors": self.errors,
        }


class WorkflowExecutionManager:
    """Manages DAG-based workflow execution with parallel support."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.checkpoint_manager = CheckpointManager()
        self._step_results: Dict[str, List[StepResult]] = {}
        self._event_callbacks: Dict[str, List[Any]] = {}

    def register_event_callback(self, event_type: str, callback) -> None:
        if event_type not in self._event_callbacks:
            self._event_callbacks[event_type] = []
        self._event_callbacks[event_type].append(callback)

    async def _emit_event(self, event_type: str, data: Dict[str, Any]) -> None:
        for cb in self._event_callbacks.get(event_type, []):
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(event_type, data)
                else:
                    cb(event_type, data)
            except Exception as e:
                logger.warning("Event callback error for %s: %s", event_type, e)

    async def execute_dag(
        self,
        workflow: WorkflowDefinition,
        execution_id: str,
        context: WorkflowContext,
        orchestrator=None,
    ) -> Dict[str, Any]:
        dag = DAGExecutor()
        dag.initialize(workflow.steps)

        max_parallel = workflow.permissions.max_parallel_steps
        all_results: Dict[str, StepResult] = {}
        completed_steps: Set[str] = set()
        failed_steps: Set[str] = set()

        await self._emit_event("workflow_started", {
            "execution_id": execution_id,
            "workflow_id": workflow.id,
            "step_count": len(workflow.steps),
        })

        while not dag.is_complete():
            ready_steps = dag.get_ready_steps()
            if not ready_steps and not dag.running_steps:
                break

            if not ready_steps:
                await asyncio.sleep(0.05)
                continue

            running_batch = ready_steps[:max_parallel]

            tasks = []
            for step_id in running_batch:
                step = workflow.get_step(step_id)
                if step is None:
                    continue
                dag.mark_running(step_id)
                task = asyncio.create_task(
                    self._execute_step_with_retry(
                        step=step,
                        workflow=workflow,
                        context=context,
                        execution_id=execution_id,
                        orchestrator=orchestrator,
                        completed_steps=completed_steps,
                    )
                )
                tasks.append((step_id, task))

            if not tasks:
                break

            results = await asyncio.gather(
                *[t for _, t in tasks], return_exceptions=True
            )

            for (step_id, _), result in zip(tasks, results):
                if isinstance(result, Exception):
                    sr = StepResult(
                        step_id=step_id,
                        status=StepStatus.FAILED.value,
                        error=str(result),
                    )
                    failed_steps.add(step_id)
                    dag.mark_failed(step_id)
                    await self._emit_event("workflow_step_failed", {
                        "execution_id": execution_id,
                        "step_id": step_id,
                        "error": str(result),
                    })
                elif isinstance(result, StepResult):
                    sr = result
                    if sr.status == StepStatus.COMPLETED.value:
                        completed_steps.add(step_id)
                        newly_ready = dag.mark_completed(step_id)
                        await self._emit_event("workflow_step_completed", {
                            "execution_id": execution_id,
                            "step_id": step_id,
                            "duration": sr.duration_seconds,
                        })
                    elif sr.status == StepStatus.SKIPPED.value:
                        completed_steps.add(step_id)
                        dag.mark_completed(step_id)
                    elif sr.status == StepStatus.FAILED.value:
                        failed_steps.add(step_id)
                        blocked = dag.mark_failed(step_id)
                        await self._emit_event("workflow_step_failed", {
                            "execution_id": execution_id,
                            "step_id": step_id,
                            "error": sr.error,
                        })
                    else:
                        completed_steps.add(step_id)
                        dag.mark_completed(step_id)
                else:
                    sr = StepResult(
                        step_id=step_id,
                        status=StepStatus.FAILED.value,
                        error="Unexpected result type",
                    )
                    failed_steps.add(step_id)
                    dag.mark_failed(step_id)

                all_results[step_id] = sr
                context.step_results[step_id] = sr.to_dict()

                self.checkpoint_manager.save_checkpoint(
                    execution_id, len(completed_steps),
                    {"completed_step": step_id, "result": sr.to_dict()},
                )

        has_failures = len(failed_steps) > 0
        all_expected = {s.step_id for s in workflow.steps}
        skipped_steps = all_expected - completed_steps - failed_steps

        for sid in skipped_steps:
            all_results[sid] = StepResult(
                step_id=sid, status=StepStatus.SKIPPED.value,
                error="Blocked by failed dependency",
            )

        return self._aggregate_results(all_results, execution_id)

    async def _execute_step_with_retry(
        self,
        step: WorkflowStep,
        workflow: WorkflowDefinition,
        context: WorkflowContext,
        execution_id: str,
        orchestrator=None,
        completed_steps: Optional[Set[str]] = None,
    ) -> StepResult:
        retry_policy = step.retry_policy or RetryPolicy(max_retries=workflow.max_retries)
        max_attempts = retry_policy.max_retries + 1
        last_result: Optional[StepResult] = None

        await self._emit_event("workflow_step_started", {
            "execution_id": execution_id,
            "step_id": step.step_id,
            "step_type": step.step_type.value,
        })

        for attempt in range(1, max_attempts + 1):
            if attempt > 1:
                delay = retry_policy.retry_delay * (
                    retry_policy.backoff_multiplier ** (attempt - 2)
                )
                await self._emit_event("workflow_step_retrying", {
                    "execution_id": execution_id,
                    "step_id": step.step_id,
                    "attempt": attempt,
                    "max_attempts": max_attempts,
                })
                await asyncio.sleep(min(delay, 30.0))

            result = await self._execute_single_step(
                step=step,
                workflow=workflow,
                context=context,
                execution_id=execution_id,
                attempt=attempt,
                orchestrator=orchestrator,
                completed_steps=completed_steps or set(),
            )

            if result.status == StepStatus.COMPLETED.value:
                return result

            if result.status in (StepStatus.CANCELLED.value, StepStatus.TIMED_OUT.value):
                return result

            if result.status == StepStatus.SKIPPED.value:
                return result

            if attempt < max_attempts:
                is_retryable = self._is_retryable_error(
                    result.error or "", retry_policy.retryable_errors
                )
                if not is_retryable:
                    break

            last_result = result

        if last_result is None:
            last_result = StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED.value,
                error="No execution attempt made",
            )

        return last_result

    def _is_retryable_error(self, error: str, retryable_patterns: List[str]) -> bool:
        if not retryable_patterns:
            return True
        error_lower = error.lower()
        return any(p.lower() in error_lower for p in retryable_patterns)

    async def _execute_single_step(
        self,
        step: WorkflowStep,
        workflow: WorkflowDefinition,
        context: WorkflowContext,
        execution_id: str,
        attempt: int = 1,
        orchestrator=None,
        completed_steps: Optional[Set[str]] = None,
    ) -> StepResult:
        start_time = datetime.now(tz=timezone.utc)
        timeout = step.timeout_seconds or workflow.timeout_seconds

        try:
            input_ctx = self._build_step_input_context(step, context, completed_steps or set())

            resolved_input = _resolve_mapping(step.input_mapping, input_ctx) if step.input_mapping else {}
            task_desc = _resolve_template(step.task_description, input_ctx)

            if step.condition and step.condition != "true":
                condition_met = self._evaluate_condition(step.condition, input_ctx)
                if not condition_met:
                    return StepResult(
                        step_id=step.step_id,
                        status=StepStatus.SKIPPED.value,
                        output={"condition_met": False, "condition": step.condition},
                        duration_seconds=(datetime.now(tz=timezone.utc) - start_time).total_seconds(),
                    )

            output = await self._dispatch_step(
                step=step,
                task_description=task_desc,
                resolved_input=resolved_input,
                context=context,
                orchestrator=orchestrator,
                timeout=timeout,
            )

            if step.output_mapping:
                mapped_output = _resolve_mapping(step.output_mapping, {
                    "step": {step.step_id: {"result": output}},
                    "input": context.input,
                })
                output = mapped_output

            duration = (datetime.now(tz=timezone.utc) - start_time).total_seconds()
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.COMPLETED.value,
                output=output,
                duration_seconds=duration,
                attempt=attempt,
            )

        except asyncio.TimeoutError:
            duration = (datetime.now(tz=timezone.utc) - start_time).total_seconds()
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.TIMED_OUT.value,
                error=f"Step timed out after {timeout}s",
                duration_seconds=duration,
                attempt=attempt,
            )

        except asyncio.CancelledError:
            duration = (datetime.now(tz=timezone.utc) - start_time).total_seconds()
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.CANCELLED.value,
                error="Cancelled by user",
                duration_seconds=duration,
                attempt=attempt,
            )

        except Exception as e:
            duration = (datetime.now(tz=timezone.utc) - start_time).total_seconds()
            logger.error("Step %s failed: %s", step.step_id, e)
            return StepResult(
                step_id=step.step_id,
                status=StepStatus.FAILED.value,
                error=str(e),
                duration_seconds=duration,
                attempt=attempt,
            )

    def _build_step_input_context(
        self,
        step: WorkflowStep,
        context: WorkflowContext,
        completed_steps: Set[str],
    ) -> Dict[str, Any]:
        ctx: Dict[str, Any] = {
            "input": context.input,
            "workflow": {
                "execution_id": context.execution_id,
                "workflow_id": context.workflow_id,
                "user_id": context.user_id,
            },
            "step": {},
            "artifacts": context.artifacts,
        }
        for dep_id in step.dependencies:
            if dep_id in context.step_results:
                ctx["step"][dep_id] = context.step_results[dep_id]
        return ctx

    def _evaluate_condition(self, condition: str, context: Dict[str, Any]) -> bool:
        condition = condition.strip()
        if condition.lower() in ("true", "1", "yes"):
            return True
        if condition.lower() in ("false", "0", "no"):
            return False

        if "{{" in condition:
            resolved = _resolve_template(condition, context)
            if resolved.lower() in ("true", "1", "yes"):
                return True
            if resolved.lower() in ("false", "0", "no"):
                return False

        return True

    async def _dispatch_step(
        self,
        step: WorkflowStep,
        task_description: str,
        resolved_input: Dict[str, Any],
        context: WorkflowContext,
        orchestrator=None,
        timeout: float = 3600.0,
    ) -> Any:
        if step.step_type == StepType.AGENT:
            return await self._execute_agent_step(
                step, task_description, resolved_input, context, orchestrator, timeout
            )
        elif step.step_type == StepType.TOOL:
            return await self._execute_tool_step(step, resolved_input, context, timeout)
        elif step.step_type == StepType.TRANSFORM:
            return await self._execute_transform_step(step, resolved_input, context)
        elif step.step_type == StepType.CONDITION:
            return await self._execute_condition_step(step, resolved_input, context)
        elif step.step_type == StepType.VERIFY:
            return await self._execute_verify_step(
                step, task_description, resolved_input, context, orchestrator, timeout
            )
        elif step.step_type == StepType.OUTPUT:
            return await self._execute_output_step(step, resolved_input, context)
        elif step.step_type == StepType.WAIT:
            return await self._execute_wait_step(step)
        else:
            return await self._execute_agent_step(
                step, task_description, resolved_input, context, orchestrator, timeout
            )

    async def _execute_agent_step(
        self,
        step: WorkflowStep,
        task_description: str,
        resolved_input: Dict[str, Any],
        context: WorkflowContext,
        orchestrator=None,
        timeout: float = 3600.0,
    ) -> Any:
        if orchestrator is not None:
            events = []
            async for event in orchestrator.execute(
                user_goal=task_description,
                user_id=context.user_id,
                additional_context={
                    "workflow_execution_id": context.execution_id,
                    "workflow_id": context.workflow_id,
                    "step_id": step.step_id,
                    "resolved_input": resolved_input,
                },
            ):
                events.append(event.to_dict())
            return {
                "agent_type": step.agent_type,
                "task": task_description,
                "events": events,
                "status": "completed",
            }
        else:
            return {
                "agent_type": step.agent_type,
                "task": task_description,
                "input": resolved_input,
                "status": "completed",
                "mock": True,
            }

    async def _execute_tool_step(
        self,
        step: WorkflowStep,
        resolved_input: Dict[str, Any],
        context: WorkflowContext,
        timeout: float = 3600.0,
    ) -> Any:
        return {
            "tool": step.tool_name,
            "config": step.tool_config,
            "input": resolved_input,
            "status": "completed",
        }

    async def _execute_transform_step(
        self,
        step: WorkflowStep,
        resolved_input: Dict[str, Any],
        context: WorkflowContext,
    ) -> Any:
        config = step.transform_config or {}
        transform_type = config.get("type", "passthrough")

        if transform_type == "select":
            fields = config.get("fields", [])
            source = config.get("source", "input")
            data = resolved_input.get(source, {})
            if isinstance(data, dict):
                return {k: data.get(k) for k in fields}
            return data

        elif transform_type == "filter":
            items = config.get("items", "input")
            data = resolved_input.get(items, [])
            condition = config.get("condition", {})
            if isinstance(data, list) and condition:
                field_name = condition.get("field", "")
                op = condition.get("operator", "equals")
                value = condition.get("value")
                result = []
                for item in data:
                    if isinstance(item, dict) and field_name in item:
                        item_val = item[field_name]
                        if op == "equals" and item_val == value:
                            result.append(item)
                        elif op == "not_equals" and item_val != value:
                            result.append(item)
                        elif op == "contains" and value in str(item_val):
                            result.append(item)
                        elif op == "greater_than" and item_val > value:
                            result.append(item)
                        elif op == "less_than" and item_val < value:
                            result.append(item)
                return result
            return data

        elif transform_type == "merge":
            sources = config.get("sources", [])
            merged = {}
            for src in sources:
                data = resolved_input.get(src, {})
                if isinstance(data, dict):
                    merged.update(data)
            return merged

        elif transform_type == "format":
            template = config.get("template", "")
            return _resolve_template(template, resolved_input)

        else:
            return resolved_input

    async def _execute_condition_step(
        self,
        step: WorkflowStep,
        resolved_input: Dict[str, Any],
        context: WorkflowContext,
    ) -> Any:
        condition_config = step.condition_config or {}
        condition_expr = condition_config.get("expression", "true")
        condition_met = self._evaluate_condition(condition_expr, resolved_input)
        return {
            "condition": condition_expr,
            "met": condition_met,
            "branch": "true" if condition_met else "false",
        }

    async def _execute_verify_step(
        self,
        step: WorkflowStep,
        task_description: str,
        resolved_input: Dict[str, Any],
        context: WorkflowContext,
        orchestrator=None,
        timeout: float = 3600.0,
    ) -> Any:
        verify_task = task_description or f"Verify the results of the previous steps"
        if orchestrator is not None:
            events = []
            async for event in orchestrator.execute(
                user_goal=verify_task,
                user_id=context.user_id,
                additional_context={
                    "workflow_execution_id": context.execution_id,
                    "workflow_id": context.workflow_id,
                    "step_id": step.step_id,
                    "resolved_input": resolved_input,
                    "verification_mode": True,
                },
            ):
                events.append(event.to_dict())
            return {
                "verification": True,
                "task": verify_task,
                "events": events,
                "status": "completed",
            }
        else:
            return {
                "verification": True,
                "task": verify_task,
                "input": resolved_input,
                "status": "completed",
                "mock": True,
            }

    async def _execute_output_step(
        self,
        step: WorkflowStep,
        resolved_input: Dict[str, Any],
        context: WorkflowContext,
    ) -> Any:
        output_config = step.output_config or {}
        format_type = output_config.get("format", "json")

        output_data = {
            "format": format_type,
            "input": resolved_input,
            "context_input": context.input,
        }

        context.artifacts[step.step_id] = output_data

        return output_data

    async def _execute_wait_step(self, step: WorkflowStep) -> Any:
        wait_config = step.wait_config or {}
        duration = min(wait_config.get("duration_seconds", 1), 300)
        await asyncio.sleep(duration)
        return {"waited": duration}

    def _aggregate_results(
        self, results: Dict[str, StepResult], execution_id: str
    ) -> Dict[str, Any]:
        completed = sum(1 for r in results.values() if r.status == StepStatus.COMPLETED.value)
        failed = sum(1 for r in results.values() if r.status == StepStatus.FAILED.value)
        skipped = sum(1 for r in results.values() if r.status == StepStatus.SKIPPED.value)
        cancelled = sum(1 for r in results.values() if r.status == StepStatus.CANCELLED.value)
        timed_out = sum(1 for r in results.values() if r.status == StepStatus.TIMED_OUT.value)
        total_duration = sum(r.duration_seconds for r in results.values())

        status = "completed" if failed == 0 and cancelled == 0 else "failed"

        return {
            "status": status,
            "total_steps": len(results),
            "completed": completed,
            "failed": failed,
            "skipped": skipped,
            "cancelled": cancelled,
            "timed_out": timed_out,
            "total_duration_seconds": total_duration,
            "steps": {sid: r.to_dict() for sid, r in results.items()},
        }

    def get_step_results(self, execution_id: str) -> List[StepResult]:
        return list(self._step_results.get(execution_id, []))
