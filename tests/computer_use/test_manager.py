"""Unit tests for ComputerUseManager and session lifecycle."""
import asyncio
import pytest
from backend.app.computer_use.manager import ComputerUseManager
from backend.app.computer_use.state import SessionStatus, ComputerAction, ActionType


class TestComputerUseManager:
    """Tests for the ComputerUseManager class."""

    def setup_method(self):
        self.manager = ComputerUseManager()

    def test_create_session(self):
        session = self.manager.create_session(user_id="test_user")
        assert session is not None
        assert session["session_id"]
        assert session["user_id"] == "test_user"
        assert session["status"] == "created"

    def test_create_session_with_domains(self):
        session = self.manager.create_session(
            user_id="test_user",
            allowed_domains=["github.com"],
            blocked_domains=["malicious.com"],
        )
        assert session is not None
        assert session["session_id"]

    def test_get_session(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        retrieved = self.manager.get_session(sid)
        assert retrieved is not None
        assert retrieved["session_id"] == sid

    def test_get_nonexistent_session(self):
        result = self.manager.get_session("nonexistent")
        assert result is None

    def test_list_sessions(self):
        self.manager.create_session(user_id="user1")
        self.manager.create_session(user_id="user2")
        sessions = self.manager.list_sessions()
        assert len(sessions) >= 2

    def test_list_sessions_by_user(self):
        self.manager.create_session(user_id="user_a")
        self.manager.create_session(user_id="user_b")
        sessions = self.manager.list_sessions(user_id="user_a")
        assert all(s["user_id"] == "user_a" for s in sessions)

    def test_start_session(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        started = self.manager.start_session(sid)
        assert started is not None
        assert started["status"] in ("ready", "running")

    def test_pause_session(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        self.manager.start_session(sid)
        paused = self.manager.pause_session(sid)
        assert paused is not None
        assert paused["status"] == "paused"

    def test_resume_session(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        self.manager.start_session(sid)
        self.manager.pause_session(sid)
        resumed = self.manager.resume_session(sid)
        assert resumed is not None
        assert resumed["status"] in ("running", "ready")

    def test_cancel_session(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        cancelled = self.manager.cancel_session(sid)
        assert cancelled is not None
        assert cancelled["status"] == "cancelled"

    def test_terminate_session(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        terminated = self.manager.terminate_session(sid)
        assert terminated is not None
        assert terminated["status"] == "terminated"

    def test_dry_run_session(self):
        session = self.manager.create_session(user_id="test_user", dry_run=True)
        assert session is not None

    def test_checkpoint(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        checkpoint = self.manager.create_checkpoint(sid)
        assert checkpoint is not None
        assert checkpoint["session_id"] == sid


class TestComputerAction:
    """Tests for ComputerAction model."""

    def test_action_creation(self):
        action = ComputerAction(
            action_type="click",
            target="submit button",
            parameters={"x": 100, "y": 200},
        )
        assert action.action_type == "click"
        assert action.target == "submit button"
        assert action.status == "pending"
        assert action.id

    def test_action_to_dict(self):
        action = ComputerAction(action_type="navigate", parameters={"url": "https://example.com"})
        d = action.to_dict()
        assert d["action_type"] == "navigate"
        assert d["parameters"]["url"] == "https://example.com"
        assert "id" in d

    def test_action_risk_level(self):
        action = ComputerAction(action_type="upload")
        assert action.risk_level == "read_only"  # default


class TestActionExecution:
    """Tests for executing actions through the manager."""

    def setup_method(self):
        self.manager = ComputerUseManager()

    def test_execute_action(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        self.manager.start_session(sid)
        action = ComputerAction(
            action_type="navigate",
            parameters={"url": "https://example.com"},
        )
        result = asyncio.get_event_loop().run_until_complete(
            self.manager.execute_action(sid, action)
        )
        assert result is not None
        assert result.get("success") is True

    def test_execute_click_action(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        self.manager.start_session(sid)
        action = ComputerAction(
            action_type="click",
            target="Submit button",
        )
        result = asyncio.get_event_loop().run_until_complete(
            self.manager.execute_action(sid, action)
        )
        assert result is not None
        assert result.get("success") is True

    def test_execute_type_action(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        self.manager.start_session(sid)
        action = ComputerAction(
            action_type="type",
            target="search box",
            parameters={"text": "hello world"},
        )
        result = asyncio.get_event_loop().run_until_complete(
            self.manager.execute_action(sid, action)
        )
        assert result is not None
        assert result.get("success") is True

    def test_execute_screenshot_action(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        self.manager.start_session(sid)
        action = ComputerAction(action_type="screenshot")
        result = asyncio.get_event_loop().run_until_complete(
            self.manager.execute_action(sid, action)
        )
        assert result is not None
        assert result.get("success") is True

    def test_execute_on_invalid_session(self):
        action = ComputerAction(action_type="click")
        result = asyncio.get_event_loop().run_until_complete(
            self.manager.execute_action("nonexistent", action)
        )
        assert result.get("success") is False


class TestActionHistory:
    """Tests for action history tracking."""

    def setup_method(self):
        self.manager = ComputerUseManager()

    def test_action_history(self):
        session = self.manager.create_session(user_id="test_user")
        sid = session["session_id"]
        self.manager.start_session(sid)
        for i in range(3):
            action = ComputerAction(action_type="click", target=f"button_{i}")
            asyncio.get_event_loop().run_until_complete(
                self.manager.execute_action(sid, action)
            )
        history = self.manager.get_action_history(sid)
        assert len(history) >= 3
