"""Tests for agent registry and base agent interface."""
import pytest
from backend.app.agents.base import BaseAgent, AgentResult, AgentCapability
from backend.app.agents.registry import AgentRegistry
from backend.app.agents.general_agent import GeneralAgent
from backend.app.agents.research_agent import ResearchAgent
from backend.app.agents.coding_agent import CodingAgent


class TestAgentResult:
    def test_default_result(self):
        result = AgentResult()
        assert result.status == "completed"
        assert result.success is True
        assert result.to_dict()["status"] == "completed"

    def test_failed_result(self):
        result = AgentResult(status="failed", errors=["error"])
        assert result.success is False

    def test_to_dict(self):
        result = AgentResult(summary="test", data={"key": "value"})
        d = result.to_dict()
        assert d["summary"] == "test"
        assert d["data"]["key"] == "value"


class TestBaseAgent:
    def test_general_agent_creation(self):
        agent = GeneralAgent()
        assert agent.agent_id == "general"
        assert agent.name == "GeneralAgent"
        assert agent.enabled is True

    def test_can_handle(self):
        agent = GeneralAgent()
        score = agent.can_handle("any task")
        assert 0.0 <= score <= 1.0

    def test_validate_input(self):
        agent = GeneralAgent()
        assert agent.validate_input({"task": "hello"}) is True
        assert agent.validate_input({}) is False


class TestAgentRegistry:
    def test_default_agents_registered(self):
        registry = AgentRegistry()
        agents = registry.list_agents()
        assert len(agents) >= 9

    def test_get_agent(self):
        registry = AgentRegistry()
        agent = registry.get_agent("general")
        assert agent is not None
        assert agent.name == "GeneralAgent"

    def test_get_nonexistent_agent(self):
        registry = AgentRegistry()
        assert registry.get_agent("nonexistent") is None

    def test_has_agent(self):
        registry = AgentRegistry()
        assert registry.has_agent("general") is True
        assert registry.has_agent("nonexistent") is False

    def test_find_best_agent_research(self):
        registry = AgentRegistry()
        best = registry.find_best_agent("search for information")
        assert best is not None
        assert best.agent_id == "research"

    def test_find_best_agent_coding(self):
        registry = AgentRegistry()
        best = registry.find_best_agent("fix this python code")
        assert best is not None
        assert best.agent_id == "coding"

    def test_find_capable_agents(self):
        registry = AgentRegistry()
        capable = registry.find_capable_agents("research and find information")
        assert len(capable) > 0
        assert capable[0][1] > 0

    def test_disable_enable_agent(self):
        registry = AgentRegistry()
        assert registry.disable_agent("general") is True
        agent = registry.get_agent("general")
        assert agent.enabled is False
        assert registry.enable_agent("general") is True
        assert agent.enabled is True

    def test_list_enabled_agents(self):
        registry = AgentRegistry()
        enabled = registry.list_enabled_agents()
        assert len(enabled) >= 9

    def test_get_agent_capabilities(self):
        registry = AgentRegistry()
        caps = registry.get_agent_capabilities("research")
        assert "web_research" in caps

    def test_get_agent_tools(self):
        registry = AgentRegistry()
        tools = registry.get_agent_tools("research")
        assert "web_search" in tools
