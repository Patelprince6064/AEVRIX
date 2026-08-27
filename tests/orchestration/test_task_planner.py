"""Tests for task planner decomposition."""
import pytest
from backend.app.orchestration.task_planner import TaskPlanner, TaskPlan


class TestTaskPlan:
    def test_add_subtask(self):
        plan = TaskPlan("test goal")
        idx = plan.add_subtask("Do something", agent_hint="research")
        assert idx == 0
        assert len(plan.subtasks) == 1

    def test_add_dependency(self):
        plan = TaskPlan("test goal")
        plan.add_subtask("Research", agent_hint="research")
        plan.add_subtask("Write", agent_hint="writing")
        plan.add_dependency(1, 0)
        assert len(plan.dependencies) == 1

    def test_to_task_graph(self):
        plan = TaskPlan("test goal")
        plan.add_subtask("Research", agent_hint="research")
        plan.add_subtask("Write", agent_hint="writing")
        plan.add_dependency(1, 0)
        graph = plan.to_task_graph()
        assert len(graph.get_all_nodes()) == 2


class TestTaskPlanner:
    def test_simple_task(self):
        planner = TaskPlanner()
        plan = planner.plan("Explain recursion in Python")
        assert len(plan.subtasks) == 1

    def test_complex_task(self):
        from backend.app.agents.registry import AgentRegistry
        from backend.app.orchestration.task_router import TaskRouter
        registry = AgentRegistry()
        router = TaskRouter(registry)
        planner = TaskPlanner(router)
        plan = planner.plan("Research AI trends and analyze my data and create charts")
        assert len(plan.subtasks) > 1
