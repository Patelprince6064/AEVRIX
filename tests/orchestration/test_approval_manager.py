"""Tests for approval manager."""
import pytest
from backend.app.orchestration.approval_manager import ApprovalManager


class TestApprovalManager:
    def test_request_approval(self):
        mgr = ApprovalManager()
        req = mgr.request_approval("task1", "research", "send email", risk_level="high")
        assert req.status == "pending"
        assert len(mgr.get_pending()) == 1

    def test_approve(self):
        mgr = ApprovalManager()
        req = mgr.request_approval("task1", "research", "send email")
        assert mgr.approve(req.id) is True
        assert req.status == "approved"
        assert len(mgr.get_pending()) == 0

    def test_reject(self):
        mgr = ApprovalManager()
        req = mgr.request_approval("task1", "research", "delete file")
        assert mgr.reject(req.id) is True
        assert req.status == "rejected"

    def test_get_pending_filtered(self):
        mgr = ApprovalManager()
        mgr.request_approval("task1", "a", "action1")
        mgr.request_approval("task2", "b", "action2")
        pending = mgr.get_pending("task1")
        assert len(pending) == 1
