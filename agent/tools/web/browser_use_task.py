"""Browser Use Task Tool — autonomous LLM-driven browser task for AEVRIX Agent.

Invoked through the existing tool-calling architecture. Server-side the tool
submits the task to BrowserUseTaskService and awaits completion (bounded by
the tool timeout); inputs are validated twice (tool schema + service layer).
"""
import logging
import time
from typing import Any, Dict

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema

logger = logging.getLogger("nova.tools.web.browser_use_task")


class BrowserUseTaskTool(BaseTool):
    """Run an autonomous natural-language browser task (research, summarize, extract)."""

    name = "browser_use_task"
    description = (
        "Run an autonomous browser task: navigate public websites, summarize pages, "
        "collect information across pages, and extract structured content. Returns a "
        "summary with grounded source URLs. Research and read-only tasks only — "
        "purchases, payments, form submissions, and account actions are refused."
    )
    permission_level: PermissionLevel = PermissionLevel.RESTRICTED
    category: str = "web"

    DEFAULT_MAX_STEPS = 10
    HARD_MAX_STEPS = 30

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="task",
                    type="string",
                    description="Natural-language browser task (e.g. 'Open the official Python website, find the current stable version, and summarize with source URL').",
                    required=True,
                ),
                ParameterProperty(
                    name="start_url",
                    type="string",
                    description="Optional starting URL (must be public http/https).",
                    required=False,
                    default="",
                ),
                ParameterProperty(
                    name="max_steps",
                    type="integer",
                    description=f"Maximum agent steps (default {self.DEFAULT_MAX_STEPS}, hard cap {self.HARD_MAX_STEPS}).",
                    required=False,
                    default=self.DEFAULT_MAX_STEPS,
                ),
                ParameterProperty(
                    name="require_approval_for_sensitive_actions",
                    type="boolean",
                    description="Stop before consequential actions instead of executing them (default true).",
                    required=False,
                    default=True,
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        start_time = time.perf_counter()
        task = (arguments.get("task", "") or "").strip()
        if not task or len(task) < 5:
            return ToolResult.fail(
                tool_name=self.name, code="INVALID_TASK",
                message="Parameter 'task' must be a descriptive string (min 5 characters).")
        if len(task) > 4000:
            return ToolResult.fail(
                tool_name=self.name, code="INVALID_TASK",
                message="Parameter 'task' exceeds 4000 characters.")

        raw_url = (arguments.get("start_url", "") or "").strip()
        start_url = raw_url or None
        if start_url and not (start_url.startswith("http://") or start_url.startswith("https://")):
            return ToolResult.fail(
                tool_name=self.name, code="INVALID_URL",
                message="Parameter 'start_url' must start with http:// or https://.")

        try:
            max_steps = int(arguments.get("max_steps", self.DEFAULT_MAX_STEPS))
        except (ValueError, TypeError):
            max_steps = self.DEFAULT_MAX_STEPS
        max_steps = max(1, min(max_steps, self.HARD_MAX_STEPS))
        require_approval = bool(arguments.get("require_approval_for_sensitive_actions", True))

        try:
            from backend.app.browser_use.adapter import BrowserUseConfigError
            from backend.app.browser_use.schemas import BrowserUseTaskRequest
            from backend.app.browser_use.service import (
                BrowserUseRejected,
                get_browser_use_service,
            )
        except Exception as exc:
            return ToolResult.fail(
                tool_name=self.name, code="UNAVAILABLE",
                message=f"Browser automation is unavailable: {exc}")

        user_id = getattr(context, "user_id", None) or "default_user"
        try:
            service = get_browser_use_service()
            response = await service.submit(
                user_id,
                BrowserUseTaskRequest(
                    task=task, start_url=start_url, max_steps=max_steps,
                    require_approval_for_sensitive_actions=require_approval))
        except BrowserUseConfigError as exc:
            return ToolResult.fail(tool_name=self.name, code="UNAVAILABLE", message=str(exc))
        except BrowserUseRejected as exc:
            return ToolResult.fail(
                tool_name=self.name, code="BLOCKED_TRANSACTION", message=str(exc))
        except Exception as exc:
            logger.warning("browser_use_task submit failed: %s", exc)
            return ToolResult.fail(
                tool_name=self.name, code="SUBMIT_FAILED",
                message="Browser task could not be started. Try again later.")

        # Await completion with bounded polling (tool timeout bounds total wait).
        import asyncio as _asyncio
        elapsed = 0.0
        poll = 2.0
        budget = 280.0
        current = response
        while current.status.value in ("queued", "running") and elapsed < budget:
            await _asyncio.sleep(poll)
            elapsed += poll
            fetched = service.get(current.task_id, user_id)
            if fetched is None:
                break
            current = fetched

        elapsed_ms = (time.perf_counter() - start_time) * 1000
        output = {
            "task_id": current.task_id,
            "status": current.status.value,
            "summary": current.summary,
            "final_url": current.final_url,
            "sources": current.sources,
            "extracted_content": current.extracted_content[:3],
            "steps": [s.model_dump() for s in current.steps[:20]],
            "requires_approval": current.requires_approval,
            "approval_reason": current.approval_reason,
            "error": current.error,
        }
        if current.status.value == "failed":
            return ToolResult.fail(
                tool_name=self.name, code="BROWSER_TASK_FAILED",
                message=current.error or "Browser task failed.",
                duration_ms=elapsed_ms, details=output)
        return ToolResult.ok(
            tool_name=self.name, output=output, duration_ms=elapsed_ms,
            metadata={"task_id": current.task_id, "status": current.status.value})
