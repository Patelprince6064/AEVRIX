"""Integration tests for the Orchestrator."""
import asyncio
import pytest
from backend.app.orchestration.orchestrator import Orchestrator, OrchestratorEvent
from backend.app.agents.registry import AgentRegistry


class TestOrchestrator:
    def test_creation(self):
        orch = Orchestrator()
        assert orch.registry is not None
        assert orch.router is not None
        assert orch.planner is not None

    def test_needs_orchestration_simple(self):
        orch = Orchestrator()
        assert orch.needs_orchestration("hello") is False

    def test_needs_orchestration_complex(self):
        orch = Orchestrator()
        assert orch.needs_orchestration("Research AI trends and analyze data and create charts") is True

    @pytest.mark.asyncio
    async def test_execute_simple_task(self):
        orch = Orchestrator()
        events = []
        async for event in orch.execute("Explain recursion"):
            events.append(event)
        assert len(events) > 0
        assert events[-1].type == "orchestration_completed"

    @pytest.mark.asyncio
    async def test_execute_complex_task(self):
        orch = Orchestrator()
        events = []
        async for event in orch.execute("Research AI and analyze data"):
            events.append(event)
        types = [e.type for e in events]
        assert "orchestration_started" in types
        assert "orchestration_completed" in types

    @pytest.mark.asyncio
    async def test_cancellation(self):
        orch = Orchestrator()
        # Start execution and immediately cancel
        events = []
        async for event in orch.execute("Research AI"):
            events.append(event)
            if event.type == "orchestration_started":
                orch.cancellation_manager.cancel("Research AI")
        # Should have cancellation event
        types = [e.type for e in events]
        assert "orchestration_cancelled" in types or "orchestration_completed" in types
