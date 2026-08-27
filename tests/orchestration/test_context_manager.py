"""Tests for context manager."""
import pytest
from backend.app.orchestration.context_manager import ContextManager
from backend.app.orchestration.task_graph import TaskGraph, TaskNode


class TestContextManager:
    def test_build_context(self):
        mgr = ContextManager()
        graph = TaskGraph()
        node = TaskNode(agent_type="research", task_description="Research AI")
        graph.add_node(node)
        ctx = mgr.build_context(node, graph)
        assert ctx["task"] == "Research AI"
        assert ctx["agent_type"] == "research"

    def test_build_context_with_deps(self):
        mgr = ContextManager()
        graph = TaskGraph()
        n1 = TaskNode(agent_type="research", task_description="Research")
        n2 = TaskNode(agent_type="writing", task_description="Write report")
        graph.add_node(n1)
        graph.add_node(n2)
        graph.add_edge(n2.task_id, n1.task_id)
        graph.mark_completed(n1.task_id, {"result": "data"})

        ctx = mgr.build_context(n2, graph)
        assert "dependency_outputs" in ctx

    def test_prepare_aggregation_context(self):
        mgr = ContextManager()
        graph = TaskGraph()
        node = TaskNode(agent_type="general", task_description="Task")
        graph.add_node(node)
        graph.mark_completed(node.task_id, {"summary": "done"})

        ctx = mgr.prepare_aggregation_context(graph, "test goal")
        assert ctx["user_goal"] == "test goal"
        assert len(ctx["completed_tasks"]) == 1
