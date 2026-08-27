"""Tests for result aggregator."""
import pytest
from backend.app.orchestration.aggregator import ResultAggregator
from backend.app.orchestration.task_graph import TaskGraph, TaskNode, TaskStatus


class TestResultAggregator:
    def test_aggregate_completed(self):
        agg = ResultAggregator()
        graph = TaskGraph()
        n1 = TaskNode(agent_type="research", task_description="Research")
        graph.add_node(n1)
        graph.mark_completed(n1.task_id, {"summary": "Found results"})

        result = agg.aggregate(graph, "test goal")
        assert result["status"] == "completed"
        assert result["completed_count"] == 1

    def test_aggregate_with_failures(self):
        agg = ResultAggregator()
        graph = TaskGraph()
        n1 = TaskNode(agent_type="a", task_description="A")
        n2 = TaskNode(agent_type="b", task_description="B")
        graph.add_node(n1)
        graph.add_node(n2)
        graph.mark_completed(n1.task_id, {"summary": "done"})
        graph.mark_failed(n2.task_id, "error")

        result = agg.aggregate(graph, "test goal")
        assert result["status"] == "partial"
        assert result["completed_count"] == 1
        assert result["failed_count"] == 1
