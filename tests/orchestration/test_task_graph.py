"""Tests for task graph dependency management."""
import pytest
from backend.app.orchestration.task_graph import TaskGraph, TaskNode, TaskStatus, TaskPriority


class TestTaskGraph:
    def test_add_node(self):
        graph = TaskGraph()
        node = TaskNode(agent_type="research", task_description="Research AI")
        graph.add_node(node)
        assert len(graph.get_all_nodes()) == 1

    def test_add_edge(self):
        graph = TaskGraph()
        n1 = TaskNode(agent_type="research", task_description="Research")
        n2 = TaskNode(agent_type="writing", task_description="Write report")
        graph.add_node(n1)
        graph.add_node(n2)
        graph.add_edge(n2.task_id, n1.task_id)
        assert n1.task_id in graph.get_dependencies(n2.task_id)

    def test_self_dependency_rejected(self):
        graph = TaskGraph()
        n1 = TaskNode(agent_type="general", task_description="Task")
        graph.add_node(n1)
        with pytest.raises(ValueError, match="depend on itself"):
            graph.add_edge(n1.task_id, n1.task_id)

    def test_cycle_detection(self):
        graph = TaskGraph()
        n1 = TaskNode(agent_type="a", task_description="A")
        n2 = TaskNode(agent_type="b", task_description="B")
        n3 = TaskNode(agent_type="c", task_description="C")
        graph.add_node(n1)
        graph.add_node(n2)
        graph.add_node(n3)
        graph.add_edge(n2.task_id, n1.task_id)
        graph.add_edge(n3.task_id, n2.task_id)
        with pytest.raises(ValueError, match="cycle"):
            graph.add_edge(n1.task_id, n3.task_id)

    def test_get_ready_tasks(self):
        graph = TaskGraph()
        n1 = TaskNode(agent_type="research", task_description="Research")
        n2 = TaskNode(agent_type="writing", task_description="Write")
        graph.add_node(n1)
        graph.add_node(n2)
        graph.add_edge(n2.task_id, n1.task_id)

        ready = graph.get_ready_tasks()
        assert len(ready) == 1
        assert ready[0].task_id == n1.task_id

    def test_mark_completed(self):
        graph = TaskGraph()
        node = TaskNode(agent_type="general", task_description="Task")
        graph.add_node(node)
        graph.mark_completed(node.task_id, {"result": "done"})
        assert node.status == TaskStatus.COMPLETED
        assert node.outputs["result"] == "done"

    def test_mark_failed_blocks_dependents(self):
        graph = TaskGraph()
        n1 = TaskNode(agent_type="a", task_description="A")
        n2 = TaskNode(agent_type="b", task_description="B")
        graph.add_node(n1)
        graph.add_node(n2)
        graph.add_edge(n2.task_id, n1.task_id)

        graph.mark_failed(n1.task_id, "error")
        assert n1.status == TaskStatus.FAILED
        assert n2.status == TaskStatus.BLOCKED

    def test_is_complete(self):
        graph = TaskGraph()
        n1 = TaskNode(agent_type="a", task_description="A")
        graph.add_node(n1)
        assert graph.is_complete() is False
        graph.mark_completed(n1.task_id)
        assert graph.is_complete() is True

    def test_topological_sort(self):
        graph = TaskGraph()
        n1 = TaskNode(agent_type="a", task_description="A")
        n2 = TaskNode(agent_type="b", task_description="B")
        n3 = TaskNode(agent_type="c", task_description="C")
        graph.add_node(n1)
        graph.add_node(n2)
        graph.add_node(n3)
        graph.add_edge(n2.task_id, n1.task_id)
        graph.add_edge(n3.task_id, n2.task_id)

        order = graph.topological_sort()
        assert order.index(n1.task_id) < order.index(n2.task_id)
        assert order.index(n2.task_id) < order.index(n3.task_id)

    def test_to_dict(self):
        graph = TaskGraph()
        node = TaskNode(agent_type="general", task_description="Task")
        graph.add_node(node)
        d = graph.to_dict()
        assert "nodes" in d
        assert node.task_id in d["nodes"]
