"""Tests for task routing."""
import pytest
from backend.app.agents.registry import AgentRegistry
from backend.app.orchestration.task_router import TaskRouter


class TestTaskRouter:
    @pytest.fixture
    def router(self):
        return TaskRouter(AgentRegistry())

    def test_route_research(self, router):
        agent_id, confidence = router.route("search for information about AI")
        assert agent_id == "research"
        assert confidence > 0.3

    def test_route_coding(self, router):
        agent_id, confidence = router.route("fix this python code bug")
        assert agent_id == "coding"
        assert confidence > 0.3

    def test_route_general_fallback(self, router):
        agent_id, confidence = router.route("hello world")
        assert agent_id == "general"

    def test_needs_multi_agent(self, router):
        assert router.needs_multi_agent("Research AI trends and analyze data and create charts") is True

    def test_single_agent_not_multi(self, router):
        assert router.needs_multi_agent("explain recursion") is False
