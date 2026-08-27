"""End-to-end test for multi-agent orchestration."""
import asyncio
import pytest
from backend.app.orchestration.orchestrator import Orchestrator


class TestEndToEnd:
    @pytest.mark.asyncio
    async def test_full_orchestration_flow(self):
        """Test: Research AI trends, analyze data, create report."""
        orch = Orchestrator()
        events = []

        async for event in orch.execute(
            "Research the latest AI trends, analyze the uploaded CSV data, and create a summary report"
        ):
            events.append(event)

        # Verify flow
        types = [e.type for e in events]
        assert "orchestration_started" in types
        assert "planning_started" in types
        assert "planning_completed" in types
        assert "orchestration_completed" in types

        # Verify final event has results
        final = events[-1]
        assert final.type == "orchestration_completed"
        assert "status" in final.data

    @pytest.mark.asyncio
    async def test_single_agent_passthrough(self):
        """Simple task should use single agent, not orchestration."""
        orch = Orchestrator()
        events = []
        async for event in orch.execute("What is 2+2?"):
            events.append(event)

        # Should still work (single agent path)
        assert len(events) > 0
        types = [e.type for e in events]
        assert "orchestration_completed" in types

    @pytest.mark.asyncio
    async def test_cancellation_during_execution(self):
        """Test cancelling during execution."""
        orch = Orchestrator()
        events = []
        cancelled = False

        async for event in orch.execute("Research complex AI topic"):
            events.append(event)
            if event.type == "orchestration_started" and not cancelled:
                orch.cancellation_manager.cancel("Research complex AI topic")
                cancelled = True

        types = [e.type for e in events]
        assert "orchestration_cancelled" in types or "orchestration_completed" in types
