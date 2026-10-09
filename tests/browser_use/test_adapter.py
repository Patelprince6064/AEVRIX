"""Unit tests: Browser Use schemas and adapter normalization (no browser needed)."""
import pytest

from backend.app.browser_use.adapter import _normalize_history
from backend.app.browser_use.schemas import (
    BrowserUseApproveRequest,
    BrowserUseTaskRequest,
    BrowserUseTaskStatus,
)
from backend.app.browser_use.security import BrowserUseSecurity


class FakeHistory:
    """Minimal stand-in for browser_use AgentHistoryList."""

    def __init__(self, final_result="", urls=None, extracted=None,
                 errors=None, successful=True, actions=None):
        self._final = final_result
        self._urls = urls or []
        self._extracted = extracted or []
        self._errors = errors or []
        self._successful = successful
        self._actions = actions or []

    def final_result(self):
        return self._final

    def urls(self):
        return self._urls

    def extracted_content(self):
        return self._extracted

    def errors(self):
        return self._errors

    def is_successful(self):
        return self._successful

    def action_names(self):
        return self._actions


class TestTaskRequestValidation:
    def test_valid_request_defaults(self):
        req = BrowserUseTaskRequest(task="Summarize the example homepage")
        assert req.max_steps == 10
        assert req.require_approval_for_sensitive_actions is True
        assert req.start_url is None

    def test_rejects_short_task(self):
        with pytest.raises(Exception):
            BrowserUseTaskRequest(task="hi")

    def test_rejects_out_of_range_steps(self):
        with pytest.raises(Exception):
            BrowserUseTaskRequest(task="Summarize example.com", max_steps=0)
        with pytest.raises(Exception):
            BrowserUseTaskRequest(task="Summarize example.com", max_steps=99)

    def test_rejects_bad_timeout(self):
        with pytest.raises(Exception):
            BrowserUseTaskRequest(task="Summarize example.com", timeout_seconds=1.0)


class TestApproveRequest:
    def test_accepts_approve_reject_case_insensitive(self):
        assert BrowserUseApproveRequest(decision="Approve").decision == "approve"
        assert BrowserUseApproveRequest(decision="REJECT").decision == "reject"

    def test_rejects_other_decisions(self):
        with pytest.raises(Exception):
            BrowserUseApproveRequest(decision="maybe")


class TestHistoryNormalization:
    def test_successful_run_maps_to_completed(self):
        history = FakeHistory(
            final_result="Python 3.12 is the current stable release.",
            urls=["https://www.python.org/", "https://www.python.org/downloads/"],
            extracted=["Python 3.12 release notes"],
            actions=["navigate_to_page", "extract_text"])
        result = _normalize_history("t1", history, BrowserUseSecurity(), 12.5)
        assert result.status == "completed"
        assert "Python 3.12" in result.summary
        assert result.final_url == "https://www.python.org/downloads/"
        assert result.sources == ["https://www.python.org/", "https://www.python.org/downloads/"]
        assert len(result.steps) == 2
        assert result.requires_approval is False
        assert result.error is None

    def test_failed_run_maps_to_failed_with_error(self):
        history = FakeHistory(final_result="", urls=[], errors=["navigation timeout"], successful=False)
        result = _normalize_history("t2", history, BrowserUseSecurity(), 3.0)
        assert result.status == "failed"
        assert result.error is not None
        assert result.error.code == "TASK_FAILED"
        assert "navigation timeout" in result.error.message

    def test_sensitive_action_triggers_approval(self):
        history = FakeHistory(
            final_result="Reached the checkout page.",
            urls=["https://shop.example.com/checkout"],
            actions=["navigate_to_page", "submit_order"])
        result = _normalize_history("t3", history, BrowserUseSecurity(), 9.0)
        assert result.status == "completed"
        assert result.requires_approval is True
        assert "submit_order" in (result.approval_reason or "")

    def test_blocked_urls_excluded_from_sources(self):
        history = FakeHistory(
            final_result="done",
            urls=["https://example.com/", "http://127.0.0.1/secret"],
            actions=["navigate_to_page"])
        result = _normalize_history("t4", history, BrowserUseSecurity(), 5.0)
        assert result.sources == ["https://example.com/"]
        assert "127.0.0.1" not in (result.final_url or "")

    def test_never_fabricates_sources(self):
        result = _normalize_history("t5", FakeHistory(), BrowserUseSecurity(), 1.0)
        assert result.sources == []
        assert result.final_url == ""

    def test_status_enum_values(self):
        assert {s.value for s in BrowserUseTaskStatus} == {
            "queued", "running", "awaiting_approval", "completed", "failed", "cancelled"}
