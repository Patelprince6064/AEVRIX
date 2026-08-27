"""Unit tests for ComputerUseAgent."""
import asyncio
import pytest
from backend.app.agents.computer_agent import ComputerUseAgent


class TestComputerUseAgent:
    """Tests for the ComputerUseAgent class."""

    def setup_method(self):
        self.agent = ComputerUseAgent()

    def test_agent_id(self):
        assert self.agent.agent_id == "computer_use"

    def test_agent_name(self):
        assert "ComputerUse" in self.agent.name

    def test_agent_capabilities(self):
        caps = self.agent.capabilities
        assert "computer_use" in caps
        assert "browser_automation" in caps

    def test_agent_has_tools(self):
        assert len(self.agent.allowed_tools) > 0
        assert "computer_session_create" in self.agent.allowed_tools

    def test_can_handle_navigate(self):
        score = self.agent.can_handle("Navigate to https://github.com")
        assert score > 0.5

    def test_can_handle_click(self):
        score = self.agent.can_handle("Click button on the page")
        assert score > 0.3

    def test_can_handle_fill_form(self):
        score = self.agent.can_handle("Fill in the form with my details")
        assert score > 0.5

    def test_can_handle_computer_use(self):
        score = self.agent.can_handle("Use computer use to automate browser")
        assert score > 0.3

    def test_can_handle_irrelevant(self):
        score = self.agent.can_handle("Calculate 2 + 2")
        assert score < 0.3

    def test_validate_input_valid(self):
        assert self.agent.validate_input({"task": "Open browser"}) is True

    def test_validate_input_invalid(self):
        assert self.agent.validate_input({}) is False
        assert self.agent.validate_input({"task": ""}) is False

    def test_validate_output_completed(self):
        from backend.app.agents.base import AgentResult
        result = AgentResult(status="completed")
        assert self.agent.validate_output(result) is True

    def test_validate_output_failed(self):
        from backend.app.agents.base import AgentResult
        result = AgentResult(status="failed")
        assert self.agent.validate_output(result) is True

    @pytest.mark.asyncio
    async def test_execute(self):
        result = await self.agent.execute({"task": "Open browser and check github.com", "user_id": "test"})
        assert result is not None
        assert result.status in ("completed", "failed")
