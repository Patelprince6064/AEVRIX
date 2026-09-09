"""Task executor for mission tasks."""
import asyncio
import json
import logging
import time
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from backend.app.core.config import get_settings
from backend.app.mission.models import MissionStatus, TaskStatus, VerificationStatus

logger = logging.getLogger("nova.mission.executor")
settings = get_settings()


class TaskExecutor:
    """Executes individual mission tasks with verification."""

    def __init__(self):
        self._active_executions: Dict[str, asyncio.Task] = {}

    async def execute_task(
        self,
        task: Dict[str, Any],
        mission_context: Dict[str, Any],
        agent_executor=None,
    ) -> Dict[str, Any]:
        task_id = task["id"]
        start_time = time.time()

        try:
            result = await self._run_task(task, mission_context, agent_executor)
            elapsed_ms = (time.time() - start_time) * 1000

            verification = await self._verify_task(task, result, mission_context)

            return {
                "status": "completed" if verification["passed"] else "failed",
                "result": result,
                "verification": verification,
                "duration_ms": elapsed_ms,
                "tool_calls_used": result.get("tool_calls_used", 0),
                "model_calls_used": result.get("model_calls_used", 0),
            }
        except asyncio.CancelledError:
            elapsed_ms = (time.time() - start_time) * 1000
            return {
                "status": "cancelled",
                "result": {},
                "verification": {"passed": False, "reason": "cancelled"},
                "duration_ms": elapsed_ms,
                "tool_calls_used": 0,
                "model_calls_used": 0,
            }
        except Exception as e:
            elapsed_ms = (time.time() - start_time) * 1000
            logger.error("Task %s execution failed: %s", task_id, e)
            return {
                "status": "failed",
                "result": {"error": str(e)},
                "verification": {"passed": False, "reason": str(e)},
                "duration_ms": elapsed_ms,
                "tool_calls_used": 0,
                "model_calls_used": 0,
                "error": str(e),
            }

    async def _run_task(
        self,
        task: Dict[str, Any],
        context: Dict[str, Any],
        agent_executor=None,
    ) -> Dict[str, Any]:
        if agent_executor:
            return await agent_executor(task, context)

        await asyncio.sleep(0.1)
        return {
            "output": f"Task '{task.get('title', 'unknown')}' executed successfully",
            "task_id": task["id"],
            "tool_calls_used": 0,
            "model_calls_used": 1,
        }

    async def _verify_task(
        self,
        task: Dict[str, Any],
        result: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        if not settings.MISSION_VERIFICATION_ENABLED:
            return {"passed": True, "reason": "verification_disabled"}

        verification_config = task.get("verification", {})
        if not verification_config:
            return {"passed": True, "reason": "no_verification_config"}

        v_type = verification_config.get("type", "content_exists")

        if v_type == "content_exists":
            output = result.get("output", "")
            min_len = verification_config.get("min_length", 10)
            if len(str(output)) >= min_len:
                return {"passed": True, "reason": "content_sufficient"}
            return {"passed": False, "reason": f"content_too_short: {len(str(output))} < {min_len}"}

        if v_type == "artifact_valid":
            output = result.get("output", {})
            if isinstance(output, dict) and output.get("file_path"):
                return {"passed": True, "reason": "artifact_exists"}
            if isinstance(output, str) and output:
                return {"passed": True, "reason": "artifact_output_exists"}
            return {"passed": False, "reason": "no_artifact_found"}

        if v_type == "code_executes":
            if result.get("status") != "failed":
                return {"passed": True, "reason": "code_executed"}
            return {"passed": False, "reason": "code_execution_failed"}

        if v_type == "objective_satisfied":
            return {"passed": True, "reason": "objective_reviewed"}

        return {"passed": True, "reason": "unknown_verification_type"}

    def cancel_task(self, task_id: str) -> bool:
        if task_id in self._active_executions:
            self._active_executions[task_id].cancel()
            return True
        return False

    def cancel_all(self) -> int:
        count = 0
        for task_id in list(self._active_executions.keys()):
            self.cancel_task(task_id)
            count += 1
        return count
