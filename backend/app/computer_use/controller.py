"""Computer-use controller — orchestrates the observe-plan-act-verify loop."""
import asyncio
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Dict, List, Optional
from backend.app.computer_use.state import (
    ComputerSessionState, ComputerAction, Observation, SessionStatus,
)
from backend.app.computer_use.sessions import SessionManager
from backend.app.computer_use.permissions import ComputerUsePermissions
from backend.app.computer_use.safety import SafetyManager
from backend.app.computer_use.observer import PageObserver
from backend.app.computer_use.planner import ComputerUsePlanner, ComputerUsePlan
from backend.app.computer_use.verifier import ComputerUseVerifier
from backend.app.computer_use.recovery import RecoveryManager
from backend.app.core.logging import logger


class ComputerController:
    """Orchestrates the computer-use observe-plan-act-verify loop."""

    def __init__(self, session_manager: Optional[SessionManager] = None):
        self.session_manager = session_manager or SessionManager()

    async def execute_goal(self, session_id: str, goal: str,
                           context: Optional[Dict] = None) -> AsyncGenerator[Dict[str, Any], None]:
        session = self.session_manager.get_session(session_id)
        if not session:
            yield {"type": "error", "message": f"Session {session_id} not found"}
            return
        session.status = SessionStatus.RUNNING
        yield {"type": "session_started", "session_id": session_id, "goal": goal}
        planner = self.session_manager.get_planner(session_id)
        if not planner:
            yield {"type": "error", "message": "No planner available"}
            return
        plan = planner.create_plan(goal, session_id, context)
        self.session_manager.set_plan(session_id, plan)
        yield {"type": "plan_created", "plan": plan.to_dict()}
        executor = self.session_manager.get_executor(session_id)
        if not executor:
            yield {"type": "error", "message": "No executor available"}
            return
        max_iterations = min(len(plan.steps) * 3, 50)
        iteration = 0
        while plan.get_current_step() and iteration < max_iterations:
            iteration += 1
            step = plan.get_current_step()
            if not step:
                break
            yield {"type": "step_started", "step": step, "iteration": iteration}
            action = plan.to_action(step)
            observation = yield {"type": "observing", "step_index": step["index"]}
            page_elements = None
            result = await executor.execute(action, session.to_dict(), page_elements)
            session.record_action(action)
            session.advance_step()
            if result.get("success"):
                plan.mark_step_completed(step["index"], result)
                verification = self.session_manager.verifier.verify_action(
                    action, observation, step.get("expected_outcome", ""))
                yield {"type": "step_completed", "step_index": step["index"],
                       "result": result, "verification": verification}
                if not verification.get("verified"):
                    recovery = self.session_manager.recovery.handle_failure(
                        session_id, action, "Verification failed")
                    if recovery.get("recovered") and recovery.get("recovery_action"):
                        yield {"type": "recovery", "recovery": recovery}
                plan.advance()
            else:
                plan.mark_step_failed(step["index"], result.get("error", ""))
                yield {"type": "step_failed", "step_index": step["index"],
                       "error": result.get("error")}
                recovery = self.session_manager.recovery.handle_failure(
                    session_id, action, result.get("error", ""))
                yield {"type": "recovery", "recovery": recovery}
                if not recovery.get("recovered"):
                    session.status = SessionStatus.FAILED
                    session.error = result.get("error")
                    yield {"type": "session_failed", "error": result.get("error")}
                    return
        if plan.get_current_step() is None:
            session.status = SessionStatus.COMPLETED
            session.ended_at = datetime.now(tz=timezone.utc)
            yield {"type": "session_completed", "session_id": session_id,
                   "summary": f"Goal achieved: {goal}"}
        else:
            session.status = SessionStatus.COMPLETED
            session.ended_at = datetime.now(tz=timezone.utc)
            yield {"type": "session_completed", "session_id": session_id,
                   "summary": f"Plan steps executed: {iteration}/{len(plan.steps)}"}

    async def execute_action(self, session_id: str, action: ComputerAction) -> Dict[str, Any]:
        session = self.session_manager.get_session(session_id)
        if not session:
            return {"success": False, "error": f"Session {session_id} not found"}
        if session.status not in (SessionStatus.RUNNING, SessionStatus.READY, SessionStatus.WAITING_APPROVAL):
            return {"success": False, "error": f"Session in invalid state: {session.status}"}
        executor = self.session_manager.get_executor(session_id)
        if not executor:
            return {"success": False, "error": "No executor available"}
        limits_ok, limit_err = self.session_manager.safety.check_action_limits(
            session.action_count, session.navigation_count, session.screenshot_count,
            session.download_count, session.upload_count)
        if not limits_ok:
            return {"success": False, "error": limit_err}
        result = await executor.execute(action, session.to_dict())
        session.record_action(action)
        if action.action_type == "navigate":
            session.current_url = action.parameters.get("url", "")
            session.navigation_count += 1
        elif action.action_type == "screenshot":
            session.screenshot_count += 1
        elif action.action_type == "download":
            session.download_count += 1
        elif action.action_type == "upload":
            session.upload_count += 1
        return result

    def get_session_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self.session_manager.get_session(session_id)
        if not session:
            return None
        plan = self.session_manager.get_plan(session_id)
        elapsed = 0.0
        if session.started_at:
            end = session.ended_at or datetime.now(tz=timezone.utc)
            elapsed = (end - session.started_at).total_seconds()
        return {
            **session.to_dict(),
            "elapsed_seconds": round(elapsed, 2),
            "plan": plan.to_dict() if plan else None,
        }
