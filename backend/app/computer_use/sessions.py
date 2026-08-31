"""Computer session management — lifecycle, persistence, checkpointing."""
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from backend.app.computer_use.state import (
    ComputerSessionState, SessionStatus, ComputerAction, Observation, TabInfo,
)
from backend.app.computer_use.safety import SafetyManager
from backend.app.computer_use.permissions import ComputerUsePermissions
from backend.app.computer_use.environment import EnvironmentManager
from backend.app.computer_use.screenshots import ScreenshotManager
from backend.app.computer_use.observer import PageObserver
from backend.app.computer_use.action_validator import ActionValidator
from backend.app.computer_use.action_executor import ActionExecutor
from backend.app.computer_use.planner import ComputerUsePlanner, ComputerUsePlan
from backend.app.computer_use.verifier import ComputerUseVerifier
from backend.app.computer_use.recovery import RecoveryManager
from backend.app.core.logging import logger
import uuid


class SessionManager:
    """Manages computer-use sessions with full lifecycle support."""

    def __init__(self, environment_manager: Optional[EnvironmentManager] = None,
                 screenshot_manager: Optional[ScreenshotManager] = None):
        self.environment_manager = environment_manager or EnvironmentManager()
        self.screenshot_manager = screenshot_manager or ScreenshotManager()
        self.safety = SafetyManager()
        self.observer = PageObserver()
        self.verifier = ComputerUseVerifier()
        self.recovery = RecoveryManager()
        self._sessions: Dict[str, ComputerSessionState] = {}
        self._executors: Dict[str, ActionExecutor] = {}
        self._planners: Dict[str, ComputerUsePlanner] = {}
        self._plans: Dict[str, ComputerUsePlan] = {}

    def create_session(self, user_id: str, task_id: Optional[str] = None,
                       workflow_id: Optional[str] = None,
                       permissions: Optional[ComputerUsePermissions] = None,
                       safety_config: Optional[Dict] = None) -> ComputerSessionState:
        session = ComputerSessionState(user_id=user_id, task_id=task_id, workflow_id=workflow_id)
        if safety_config:
            for k, v in safety_config.items():
                if hasattr(self.safety, k):
                    setattr(self.safety, k, v)
        env = self.environment_manager.create_environment(
            env_id=session.session_id, user_id=user_id)
        session.environment_id = env.env_id
        perms = permissions or ComputerUsePermissions()
        executor = ActionExecutor(
            safety=self.safety, permissions=perms,
            environment_manager=self.environment_manager,
            screenshot_manager=self.screenshot_manager,
        )
        self._executors[session.session_id] = executor
        self._planners[session.session_id] = ComputerUsePlanner(self.safety)
        self._sessions[session.session_id] = session
        session.status = SessionStatus.CREATED
        logger.info(f"Created computer session: {session.session_id}")
        return session

    def get_session(self, session_id: str) -> Optional[ComputerSessionState]:
        return self._sessions.get(session_id)

    def start_session(self, session_id: str) -> Optional[ComputerSessionState]:
        session = self._sessions.get(session_id)
        if not session:
            return None
        session.status = SessionStatus.INITIALIZING
        self.environment_manager.start_environment(session.environment_id)
        session.status = SessionStatus.READY
        session.started_at = datetime.now(tz=timezone.utc)
        session.last_activity_at = datetime.now(tz=timezone.utc)
        logger.info(f"Started session: {session_id}")
        return session

    def pause_session(self, session_id: str) -> Optional[ComputerSessionState]:
        session = self._sessions.get(session_id)
        if not session or session.status not in (SessionStatus.RUNNING, SessionStatus.READY):
            return None
        session.status = SessionStatus.PAUSED
        session.last_activity_at = datetime.now(tz=timezone.utc)
        logger.info(f"Paused session: {session_id}")
        return session

    def resume_session(self, session_id: str) -> Optional[ComputerSessionState]:
        session = self._sessions.get(session_id)
        if not session or session.status != SessionStatus.PAUSED:
            return None
        session.status = SessionStatus.RUNNING
        session.last_activity_at = datetime.now(tz=timezone.utc)
        logger.info(f"Resumed session: {session_id}")
        return session

    def cancel_session(self, session_id: str) -> Optional[ComputerSessionState]:
        session = self._sessions.get(session_id)
        if not session:
            return None
        session.status = SessionStatus.CANCELLED
        session.ended_at = datetime.now(tz=timezone.utc)
        self.environment_manager.stop_environment(session.environment_id)
        logger.info(f"Cancelled session: {session_id}")
        return session

    def terminate_session(self, session_id: str) -> Optional[ComputerSessionState]:
        session = self._sessions.get(session_id)
        if not session:
            return None
        session.status = SessionStatus.TERMINATED
        session.ended_at = datetime.now(tz=timezone.utc)
        self.environment_manager.destroy_environment(session.environment_id)
        self.screenshot_manager.cleanup_session(session_id)
        self.observer.clear_history(session_id)
        self.verifier.clear_history(session_id)
        self.recovery.clear_history(session_id)
        self._executors.pop(session_id, None)
        self._planners.pop(session_id, None)
        self._plans.pop(session_id, None)
        logger.info(f"Terminated session: {session_id}")
        return session

    def list_sessions(self, user_id: Optional[str] = None) -> List[Dict]:
        sessions = list(self._sessions.values())
        if user_id:
            sessions = [s for s in sessions if s.user_id == user_id]
        return [s.to_dict() for s in sessions]

    def get_executor(self, session_id: str) -> Optional[ActionExecutor]:
        return self._executors.get(session_id)

    def get_planner(self, session_id: str) -> Optional[ComputerUsePlanner]:
        return self._planners.get(session_id)

    def set_plan(self, session_id: str, plan: ComputerUsePlan) -> None:
        self._plans[session_id] = plan

    def get_plan(self, session_id: str) -> Optional[ComputerUsePlan]:
        return self._plans.get(session_id)

    def create_checkpoint(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self._sessions.get(session_id)
        if not session:
            return None
        plan = self._plans.get(session_id)
        return {
            "session_id": session_id,
            "state": session.to_dict(),
            "plan": plan.to_dict() if plan else None,
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
        }

    def restore_checkpoint(self, checkpoint: Dict[str, Any]) -> Optional[ComputerSessionState]:
        session_id = checkpoint.get("session_id", "")
        session = self._sessions.get(session_id)
        if not session:
            return None
        state_data = checkpoint.get("state", {})
        session.current_url = state_data.get("current_url", "")
        session.current_step = state_data.get("current_step", 0)
        session.action_count = state_data.get("action_count", 0)
        session.status = SessionStatus.RUNNING
        session.last_activity_at = datetime.now(tz=timezone.utc)
        return session
