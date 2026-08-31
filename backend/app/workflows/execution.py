import json
import asyncio
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any

from backend.app.workflows.definition import WorkflowDefinition, WorkflowStep, ExecutionStatus
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


class StepResult:
    """Result of executing a single workflow step."""

    def __init__(self, step_id: str, status: str, output: Any = None, error: Optional[str] = None, duration_seconds: float = 0.0):
        self.step_id = step_id
        self.status = status
        self.output = output
        self.error = error
        self.duration_seconds = duration_seconds

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "status": self.status,
            "output": self.output,
            "error": self.error,
            "duration_seconds": self.duration_seconds,
        }


class CheckpointManager:
    """Manages workflow execution checkpoints for recovery."""

    def __init__(self):
        self._checkpoints: Dict[str, List[Dict[str, Any]]] = {}  # execution_id -> list of checkpoints

    def save_checkpoint(self, execution_id: str, step_index: int, state: Dict[str, Any]) -> Dict[str, Any]:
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

    def get_checkpoint_at_step(self, execution_id: str, step_index: int) -> Optional[Dict[str, Any]]:
        for cp in reversed(self._checkpoints.get(execution_id, [])):
            if cp["step_index"] == step_index:
                return cp
        return None

    def list_checkpoints(self, execution_id: str) -> List[Dict[str, Any]]:
        return self._checkpoints.get(execution_id, [])


class WorkflowExecutionManager:
    """Manages workflow step execution, checkpoints, and result aggregation."""

    def __init__(self, settings=None):
        self.settings = settings or get_settings()
        self.checkpoint_manager = CheckpointManager()
        self._step_results: Dict[str, List[StepResult]] = {}

    async def execute_step(self, execution_id: str, step: WorkflowStep, step_index: int, context: Dict[str, Any]) -> StepResult:
        """Execute a single workflow step."""
        start_time = datetime.now(tz=timezone.utc)
        
        try:
            # Simulate agent execution (in real implementation, would dispatch to AgentRegistry)
            # For now, return a placeholder result
            output = {
                "step_id": step.step_id,
                "agent_type": step.agent_type,
                "task": step.task_description,
                "executed_at": start_time.isoformat(),
                "status": "completed",
            }
            
            duration = (datetime.now(tz=timezone.utc) - start_time).total_seconds()
            result = StepResult(step_id=step.step_id, status="completed", output=output, duration_seconds=duration)
            
            # Save checkpoint
            self.checkpoint_manager.save_checkpoint(execution_id, step_index, {
                "completed_step": step.step_id,
                "result": output,
            })
            
            return result

        except asyncio.CancelledError:
            duration = (datetime.now(tz=timezone.utc) - start_time).total_seconds()
            return StepResult(step_id=step.step_id, status="cancelled", error="Cancelled by user", duration_seconds=duration)

        except Exception as e:
            duration = (datetime.now(tz=timezone.utc) - start_time).total_seconds()
            logger.error(f"Step {step.step_id} failed: {e}")
            return StepResult(step_id=step.step_id, status="failed", error=str(e), duration_seconds=duration)

    async def execute_steps(self, execution_id: str, steps: List[WorkflowStep], context: Dict[str, Any], on_failure: str = "fail") -> List[StepResult]:
        """Execute steps sequentially, handling failures according to policy."""
        results = []
        
        for i, step in enumerate(steps):
            result = await self.execute_step(execution_id, step, i, context)
            results.append(result)
            
            if result.status == "failed":
                if on_failure == "fail":
                    # Mark remaining steps as skipped
                    for remaining_step in steps[i+1:]:
                        results.append(StepResult(step_id=remaining_step.step_id, status="skipped", error="Previous step failed"))
                    break
                elif on_failure == "skip":
                    continue
                elif on_failure == "retry":
                    # Retry once
                    result = await self.execute_step(execution_id, step, i, context)
                    results.append(result)
                    if result.status == "failed":
                        for remaining_step in steps[i+1:]:
                            results.append(StepResult(step_id=remaining_step.step_id, status="skipped", error="Retry failed"))
                        break
        
        self._step_results[execution_id] = results
        return results

    def get_step_results(self, execution_id: str) -> List[StepResult]:
        return self._step_results.get(execution_id, [])

    def aggregate_results(self, results: List[StepResult]) -> Dict[str, Any]:
        """Aggregate step results into a summary."""
        completed = sum(1 for r in results if r.status == "completed")
        failed = sum(1 for r in results if r.status == "failed")
        skipped = sum(1 for r in results if r.status == "skipped")
        cancelled = sum(1 for r in results if r.status == "cancelled")
        total_duration = sum(r.duration_seconds for r in results)
        
        status = "completed" if failed == 0 and cancelled == 0 else "failed"
        
        return {
            "status": status,
            "total_steps": len(results),
            "completed": completed,
            "failed": failed,
            "skipped": skipped,
            "cancelled": cancelled,
            "total_duration_seconds": total_duration,
            "steps": [r.to_dict() for r in results],
        }
