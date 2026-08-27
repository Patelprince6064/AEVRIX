"""ComputerUseAgent — specialized agent for browser automation and desktop interaction."""
from typing import Any, Dict, List, Optional
import uuid

from backend.app.agents.base import AgentCapability, AgentResult, BaseAgent
from backend.app.agents.config import AgentConfig
from backend.app.computer_use.manager import ComputerUseManager
from backend.app.computer_use.state import ComputerAction, ActionType
from backend.app.core.logging import logger


COMPUTER_USE_AGENT_CONFIG = AgentConfig(
    name="ComputerUseAgent",
    capabilities=["computer_use", "browser_automation", "ui_interaction", "form_interaction"],
    tools=[
        "computer_session_create", "computer_session_start", "computer_session_pause",
        "computer_session_resume", "computer_session_cancel", "computer_session_status",
        "computer_action_execute", "computer_action_history", "computer_screenshots",
        "browser_open", "browser_read", "browser_scroll", "browser_back", "browser_click",
        "web_search", "open_url", "extract_page",
    ],
    enabled=True,
    max_steps=30,
    timeout_seconds=300.0,
)

_COMPUTER_KEYWORDS = {
    "open browser", "navigate to", "click button", "fill form", "submit form",
    "type text", "select option", "scroll page", "take screenshot", "upload file",
    "download file", "switch tab", "open tab", "close tab", "go back", "go forward",
    "fill in", "enter text", "press key", "drag", "drop", "check", "uncheck",
    "computer use", "browser automation", "ui interaction", "desktop",
    "open website", "browse website", "interact with page", "automate browser",
}


class ComputerUseAgent(BaseAgent):
    """Agent specialized in computer-use operations: browser automation, form filling, and UI interaction."""

    def __init__(self) -> None:
        cfg = COMPUTER_USE_AGENT_CONFIG
        super().__init__(
            agent_id="computer_use",
            name=cfg.name,
            description="Handles computer-use operations: browser automation, form filling, UI interaction, screenshots, and desktop workflows.",
            capabilities=cfg.capabilities,
            allowed_tools=cfg.tools,
            permission_level="RESTRICTED",
            max_timeout=cfg.timeout_seconds,
            max_retries=3,
            fallback_agent_id="browser",
        )
        self._config = cfg
        self._manager = ComputerUseManager.get_instance()

    def can_handle(self, task_description: str) -> float:
        tokens = set(task_description.lower().split())
        overlap = tokens & _COMPUTER_KEYWORDS
        if overlap:
            return min(0.95, 0.6 + 0.1 * len(overlap))
        phrase_overlap = sum(1 for kw in _COMPUTER_KEYWORDS if kw in task_description.lower())
        if phrase_overlap:
            return min(0.95, 0.5 + 0.15 * phrase_overlap)
        return 0.05

    async def execute(self, task_context: Dict[str, Any]) -> AgentResult:
        task = task_context.get("task", "")
        user_id = task_context.get("user_id", "default_user")
        conversation_id = task_context.get("conversation_id", "")
        logger.info(f"ComputerUseAgent executing: {task[:80]}")

        try:
            session = self._manager.create_session(
                user_id=user_id,
                task_id=conversation_id or str(uuid.uuid4()),
                dry_run=task_context.get("dry_run", False),
            )
            session_id = session["session_id"]
            self._manager.start_session(session_id)

            goal_result = []
            async for event in self._manager.execute_goal(session_id, task):
                goal_result.append(event)

            status = self._manager.get_session_status(session_id)
            return AgentResult(
                status="completed",
                summary=f"ComputerUseAgent completed: {task[:200]}",
                data={
                    "task": task,
                    "session_id": session_id,
                    "status": status.get("status") if status else "unknown",
                    "action_count": status.get("action_count", 0) if status else 0,
                    "events": goal_result[-3:] if goal_result else [],
                },
                evidence=[{"type": "computer_session", "session_id": session_id}],
            )
        except Exception as e:
            logger.error(f"ComputerUseAgent error: {e}")
            return AgentResult(
                status="failed",
                summary=f"ComputerUseAgent failed: {str(e)[:200]}",
                errors=[str(e)],
            )

    def validate_input(self, task_context: Dict[str, Any]) -> bool:
        return "task" in task_context and isinstance(task_context["task"], str) and len(task_context["task"].strip()) > 0

    def validate_output(self, result: AgentResult) -> bool:
        return result.status in ("completed", "failed", "cancelled")
