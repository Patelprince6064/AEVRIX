"""Tests for task scheduler."""
import asyncio
import pytest
from backend.app.orchestration.scheduler import TaskScheduler
from backend.app.orchestration.task_graph import TaskGraph, TaskNode


class TestTaskScheduler:
    def test_can_start_new(self):
        scheduler = TaskScheduler(max_concurrent=2)
        assert scheduler.can_start_new() is True

    def test_schedule_ready_tasks(self):
        scheduler = TaskScheduler(max_concurrent=4)
        graph = TaskGraph()
        node = TaskNode(agent_type="general", task_description="Task")
        graph.add_node(node)
        ready = scheduler.schedule_ready_tasks(graph)
        assert len(ready) == 1
        assert node.status.value == "queued"

    def test_concurrency_limit(self):
        scheduler = TaskScheduler(max_concurrent=1)
        graph = TaskGraph()
        n1 = TaskNode(agent_type="a", task_description="A")
        n2 = TaskNode(agent_type="b", task_description="B")
        graph.add_node(n1)
        graph.add_node(n2)
        ready = scheduler.schedule_ready_tasks(graph)
        assert len(ready) == 1
