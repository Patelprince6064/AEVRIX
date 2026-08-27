"""Tests for cancellation manager."""
import asyncio
import pytest
from backend.app.orchestration.cancellation import CancellationManager
from backend.app.orchestration.task_graph import TaskGraph, TaskNode


class TestCancellationManager:
    def test_register_and_cancel(self):
        mgr = CancellationManager()
        event = mgr.register_task("task1")
        assert mgr.is_cancelled("task1") is False
        assert mgr.cancel("task1") is True
        assert mgr.is_cancelled("task1") is True
        assert event.is_set()

    def test_unregister(self):
        mgr = CancellationManager()
        mgr.register_task("task1")
        mgr.unregister_task("task1")
        assert mgr.get_event("task1") is None

    def test_cancel_all(self):
        mgr = CancellationManager()
        mgr.register_task("t1")
        mgr.register_task("t2")
        count = mgr.cancel_all()
        assert count == 2

    def test_cancel_all_with_graph(self):
        mgr = CancellationManager()
        graph = TaskGraph()
        n1 = TaskNode(agent_type="a", task_description="A")
        graph.add_node(n1)
        mgr.cancel_all(graph)
        assert n1.status.value == "cancelled"
