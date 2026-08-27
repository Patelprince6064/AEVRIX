"""ComputerUseManager — top-level manager for all computer-use operations."""
from typing import Any, AsyncGenerator, Dict, List, Optional
from backend.app.computer_use.sessions import SessionManager
from backend.app.computer_use.controller import ComputerController
from backend.app.computer_use.permissions import ComputerUsePermissions
from backend.app.computer_use.state import ComputerAction, ComputerSessionState, SessionStatus
from backend.app.computer_use.environment import EnvironmentManager
from backend.app.computer_use.screenshots import ScreenshotManager
from backend.app.core.logging import logger
import uuid


class ComputerUseManager:
    """Top-level manager for computer-use sessions, actions, and operations."""

    _instance: Optional["ComputerUseManager"] = None

    def __init__(self):
        self.session_manager = SessionManager()
        self.controller = ComputerController(self.session_manager)

    @classmethod
    def get_instance(cls) -> "ComputerUseManager":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def create_session(self, user_id: str, task_id: Optional[str] = None,
                       workflow_id: Optional[str] = None,
                       allowed_domains: Optional[List[str]] = None,
                       blocked_domains: Optional[List[str]] = None,
                       requires_approval_for: Optional[List[str]] = None,
                       dry_run: bool = False) -> Dict[str, Any]:
        perms = ComputerUsePermissions(
            allowed_domains=allowed_domains,
            blocked_domains=blocked_domains,
            requires_approval_for=requires_approval_for or ["upload", "download"],
            dry_run=dry_run,
        )
        session = self.session_manager.create_session(
            user_id=user_id, task_id=task_id, workflow_id=workflow_id, permissions=perms)
        return session.to_dict()

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self.session_manager.get_session(session_id)
        return session.to_dict() if session else None

    def list_sessions(self, user_id: Optional[str] = None) -> List[Dict]:
        return self.session_manager.list_sessions(user_id)

    def start_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self.session_manager.start_session(session_id)
        return session.to_dict() if session else None

    def pause_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self.session_manager.pause_session(session_id)
        return session.to_dict() if session else None

    def resume_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self.session_manager.resume_session(session_id)
        return session.to_dict() if session else None

    def cancel_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self.session_manager.cancel_session(session_id)
        return session.to_dict() if session else None

    def terminate_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self.session_manager.terminate_session(session_id)
        return session.to_dict() if session else None

    async def execute_goal(self, session_id: str, goal: str,
                           context: Optional[Dict] = None) -> AsyncGenerator[Dict[str, Any], None]:
        async for event in self.controller.execute_goal(session_id, goal, context):
            yield event

    async def execute_action(self, session_id: str, action: ComputerAction) -> Dict[str, Any]:
        return await self.controller.execute_action(session_id, action)

    def get_session_status(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self.controller.get_session_status(session_id)

    def get_action_history(self, session_id: str) -> List[Dict]:
        session = self.session_manager.get_session(session_id)
        return session.action_history if session else []

    def get_screenshots(self, session_id: str) -> List[Dict]:
        return self.session_manager.screenshot_manager.list_session_screenshots(session_id)

    def create_checkpoint(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self.session_manager.create_checkpoint(session_id)

    def restore_checkpoint(self, checkpoint: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        session = self.session_manager.restore_checkpoint(checkpoint)
        return session.to_dict() if session else None

    def get_verification_summary(self, session_id: str) -> Dict[str, Any]:
        return self.session_manager.verifier.get_verification_summary(session_id)

    def get_recovery_history(self, session_id: str) -> List[Dict]:
        return self.session_manager.recovery.get_recovery_history(session_id)
