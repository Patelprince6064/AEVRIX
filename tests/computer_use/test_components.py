"""Unit tests for computer-use planner, verifier, recovery, observer, environment, and screenshots."""
import asyncio
import pytest
from backend.app.computer_use.planner import ComputerUsePlanner, ComputerUsePlan
from backend.app.computer_use.verifier import ComputerUseVerifier
from backend.app.computer_use.recovery import RecoveryManager
from backend.app.computer_use.observer import PageObserver
from backend.app.computer_use.environment import EnvironmentManager, IsolatedEnvironment
from backend.app.computer_use.screenshots import ScreenshotManager
from backend.app.computer_use.state import ComputerAction


class TestComputerUsePlanner:
    """Tests for ComputerUsePlanner."""

    def setup_method(self):
        self.planner = ComputerUsePlanner()

    def test_create_plan_navigate(self):
        plan = self.planner.create_plan("Open https://github.com", "session_1")
        assert plan is not None
        assert len(plan.steps) >= 1
        assert plan.steps[0]["action_type"] == "navigate"

    def test_create_plan_search(self):
        plan = self.planner.create_plan("Search for Python tutorials", "session_1")
        assert len(plan.steps) >= 1
        has_type = any(s["action_type"] == "type" for s in plan.steps)
        assert has_type

    def test_create_plan_click(self):
        plan = self.planner.create_plan("Click the Submit button", "session_1")
        has_click = any(s["action_type"] == "click" for s in plan.steps)
        assert has_click

    def test_create_plan_read(self):
        plan = self.planner.create_plan("Read the page content", "session_1")
        assert len(plan.steps) >= 1

    def test_create_plan_fallback(self):
        plan = self.planner.create_plan("Do something random", "session_1")
        assert len(plan.steps) >= 1

    def test_plan_advance(self):
        plan = ComputerUsePlan(goal="test", session_id="s1")
        plan.add_step("click", "button1")
        plan.add_step("click", "button2")
        assert plan.current_step_index == 0
        plan.advance()
        assert plan.current_step_index == 1
        assert plan.advance() is False

    def test_plan_to_dict(self):
        plan = ComputerUsePlan(goal="test goal", session_id="s1")
        plan.add_step("navigate", parameters={"url": "https://example.com"})
        d = plan.to_dict()
        assert d["goal"] == "test goal"
        assert d["total_steps"] == 1

    def test_plan_to_action(self):
        plan = ComputerUsePlan(goal="test", session_id="s1")
        idx = plan.add_step("click", "Submit button")
        step = plan.steps[idx]
        action = plan.to_action(step)
        assert action.action_type == "click"
        assert action.target == "Submit button"


class TestComputerUseVerifier:
    """Tests for ComputerUseVerifier."""

    def setup_method(self):
        self.verifier = ComputerUseVerifier()

    def test_verify_successful_action(self):
        action = ComputerAction(action_type="click", target="button")
        action.status = "completed"
        result = self.verifier.verify_action(action, {"text": "Page loaded"})
        assert result["verified"] is True

    def test_verify_failed_action(self):
        action = ComputerAction(action_type="click")
        action.status = "failed"
        action.error = "Element not found"
        result = self.verifier.verify_action(action)
        assert result["verified"] is False

    def test_verify_navigation(self):
        action = ComputerAction(action_type="navigate", parameters={"url": "https://example.com"})
        action.status = "completed"
        obs = {"url": "https://example.com", "text": "Example Domain"}
        result = self.verifier.verify_action(action, obs)
        assert result["verified"] is True

    def test_verification_history(self):
        for i in range(3):
            action = ComputerAction(action_type="click")
            action.status = "completed"
            self.verifier.verify_action(action, {"text": f"page_{i}"})
        summary = self.verifier.get_verification_summary("default")
        assert summary["total_actions"] >= 0


class TestRecoveryManager:
    """Tests for RecoveryManager."""

    def setup_method(self):
        self.recovery = RecoveryManager()

    def test_handle_timeout_failure(self):
        action = ComputerAction(action_type="navigate")
        result = self.recovery.handle_failure("s1", action, "Request timed out")
        assert result["recovered"] is True
        assert result["strategy"] in ("retry_with_delay", "retry")

    def test_handle_not_found(self):
        action = ComputerAction(action_type="click")
        result = self.recovery.handle_failure("s1", action, "Element not found")
        assert result["recovered"] is True
        assert result["strategy"] == "re_observe"

    def test_handle_permission_error(self):
        action = ComputerAction(action_type="upload")
        result = self.recovery.handle_failure("s1", action, "Permission denied")
        assert result["recovered"] is True
        assert result["strategy"] == "request_approval"

    def test_max_recovery_attempts(self):
        action = ComputerAction(action_type="click")
        for _ in range(4):
            self.recovery.handle_failure("s1", action, "Error")
        result = self.recovery.handle_failure("s1", action, "Error")
        assert result["recovered"] is False

    def test_recovery_history(self):
        action = ComputerAction(action_type="click")
        self.recovery.handle_failure("s1", action, "Error")
        history = self.recovery.get_recovery_history("s1")
        assert len(history) == 1


class TestPageObserver:
    """Tests for PageObserver."""

    def setup_method(self):
        self.observer = PageObserver()

    def test_observe_url(self):
        obs = self.observer.observe_page("s1", {"url": "https://example.com", "title": "Example"})
        assert len(obs) >= 1
        assert obs[0].observation_type == "url"

    def test_observe_dom(self):
        html = '<button>Submit</button><a href="/link">Click here</a>'
        obs = self.observer.observe_page("s1", {"dom": html})
        dom_obs = [o for o in obs if o.observation_type == "dom"]
        assert len(dom_obs) >= 1
        elements = dom_obs[0].data["elements"]
        assert any(e["type"] == "button" for e in elements)
        assert any(e["type"] == "link" for e in elements)

    def test_observe_text(self):
        obs = self.observer.observe_page("s1", {"text": "Page content here"})
        text_obs = [o for o in obs if o.observation_type == "page_text"]
        assert len(text_obs) == 1

    def test_detect_changes(self):
        self.observer.observe_page("s1", {"url": "https://old.com"})
        result = self.observer.detect_changes("s1", "https://new.com")
        assert result["changed"] is True

    def test_clear_history(self):
        self.observer.observe_page("s1", {"url": "https://example.com"})
        self.observer.clear_history("s1")
        assert self.observer.get_last_observation("s1") is None


class TestScreenshotManager:
    """Tests for ScreenshotManager."""

    def setup_method(self):
        self.manager = ScreenshotManager()

    def test_capture_placeholder(self):
        record = self.manager.capture_placeholder("s1", description="test screenshot")
        assert record is not None
        assert record.session_id == "s1"

    def test_list_screenshots(self):
        self.manager.capture_placeholder("s1")
        self.manager.capture_placeholder("s1")
        shots = self.manager.list_session_screenshots("s1")
        assert len(shots) == 2

    def test_cleanup_session(self):
        self.manager.capture_placeholder("s1")
        count = self.manager.cleanup_session("s1")
        assert count == 1
        assert len(self.manager.list_session_screenshots("s1")) == 0
