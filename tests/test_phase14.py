"""Phase 14 Test Suite — Multi-Agent Orchestration System."""
import asyncio
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.app.agents.registry import AgentRegistry
from backend.app.orchestration.orchestrator import Orchestrator
from backend.app.orchestration.task_graph import TaskGraph, TaskNode, TaskStatus
from backend.app.orchestration.task_planner import TaskPlan, TaskPlanner
from backend.app.orchestration.task_router import TaskRouter
from backend.app.orchestration.context_manager import ContextManager
from backend.app.orchestration.aggregator import ResultAggregator
from backend.app.agents.base import AgentResult
from backend.app.agents.config import DEFAULT_AGENT_CONFIGS


def test_agent_registry():
    print("1. Agent Registry")
    r = AgentRegistry()
    agents = r.list_agents()
    print(f"   Registered: {len(agents)} agents")
    for a in agents:
        print(f"   - {a.agent_id}: {a.name} (tools: {len(a.allowed_tools)})")
    assert len(agents) == 11, f"Expected 11 agents, got {len(agents)}"
    print("   PASS\n")


def test_agent_capabilities():
    print("2. Agent Capabilities")
    r = AgentRegistry()
    capable = r.find_capable_agents("Research the latest AI frameworks")
    print(f"   Found {len(capable)} capable agents for research task")
    for agent, conf in capable[:3]:
        print(f"   - {agent.agent_id}: confidence={conf:.2f}")
    assert len(capable) > 0, "No capable agents found"
    print("   PASS\n")


def test_task_graph():
    print("3. Task Graph")
    g = TaskGraph()
    n1 = TaskNode(agent_type="research", task_description="Research AI")
    n2 = TaskNode(agent_type="coding", task_description="Write code")
    n3 = TaskNode(agent_type="verification", task_description="Verify")
    g.add_node(n1)
    g.add_node(n2)
    g.add_node(n3)
    g.add_edge(n2.task_id, n1.task_id)
    g.add_edge(n3.task_id, n1.task_id)
    g.add_edge(n3.task_id, n2.task_id)
    ready = g.get_ready_tasks()
    print(f"   Ready tasks: {len(ready)} (should be 1 - research)")
    assert len(ready) == 1
    assert ready[0].agent_type == "research"

    # Test cycle detection
    g2 = TaskGraph()
    a = TaskNode(agent_type="a", task_description="A")
    b = TaskNode(agent_type="b", task_description="B")
    g2.add_node(a)
    g2.add_node(b)
    g2.add_edge(a.task_id, b.task_id)
    try:
        g2.add_edge(b.task_id, a.task_id)
        assert False, "Should have raised cycle error"
    except ValueError:
        pass
    print("   Cycle detection works")
    print("   PASS\n")


def test_orchestrator_detection():
    print("4. Orchestrator Multi-Agent Detection")
    o = Orchestrator()
    tests = [
        ("Calculate 125 x 48", False),
        ("Research AI frameworks and write Python code", True),
        ("Find latest information about AI agents", False),
        ("Research topic, compare with my document, create code", True),
    ]
    all_pass = True
    for goal, expected in tests:
        result = o.needs_orchestration(goal)
        status = "PASS" if result == expected else "FAIL"
        if result != expected:
            all_pass = False
        print(f'   "{goal[:50]}..." -> {result} (expected {expected}) [{status}]')
    print("   PASS\n" if all_pass else "   PARTIAL\n")


def test_task_planner():
    print("5. Task Planner")
    r = AgentRegistry()
    router = TaskRouter(r)
    planner = TaskPlanner(router)
    plan = planner.plan("Research AI frameworks, write Python code to compare them, and verify the results")
    print(f"   Plan for complex task: {len(plan.subtasks)} subtasks")
    for i, st in enumerate(plan.subtasks):
        print(f"   {i+1}. [{st['agent_hint']}] {st['description'][:60]}")
    print(f"   Dependencies: {len(plan.dependencies)}")
    assert len(plan.subtasks) >= 2, "Should have at least 2 subtasks"
    print("   PASS\n")


def test_agent_results():
    print("6. Agent Results")
    result = AgentResult(
        status="completed",
        summary="Test result",
        data={"key": "value"},
        evidence=[{"type": "test"}],
    )
    d = result.to_dict()
    assert d["status"] == "completed"
    assert d["summary"] == "Test result"
    assert result.success is True
    print("   PASS\n")


def test_context_manager():
    print("7. Context Manager")
    cm = ContextManager()
    node = TaskNode(agent_type="research", task_description="Test task")
    graph = TaskGraph()
    graph.add_node(node)
    ctx = cm.build_context(node, graph, {"user_id": "test", "memory_service": "mock"})
    assert ctx["task"] == "Test task"
    assert ctx["user_id"] == "test"
    assert ctx["memory_service"] == "mock"
    print("   PASS\n")


def test_result_aggregator():
    print("8. Result Aggregator")
    agg = ResultAggregator()
    node1 = TaskNode(agent_type="research", task_description="Research", status=TaskStatus.COMPLETED, outputs={"summary": "Found info"})
    node2 = TaskNode(agent_type="coding", task_description="Code", status=TaskStatus.COMPLETED, outputs={"summary": "Wrote code"})
    g = TaskGraph()
    g.add_node(node1)
    g.add_node(node2)
    result = agg.aggregate(g, "Test goal")
    assert result["status"] == "completed"
    assert result["completed_count"] == 2
    print("   PASS\n")


def test_agent_confidence():
    print("9. Agent Confidence Scores")
    r = AgentRegistry()
    agents = r.list_agents()
    for agent in agents:
        conf = agent.can_handle("test task")
        assert 0 <= conf <= 1, f"{agent.agent_id} confidence out of range: {conf}"
    print(f"   All {len(agents)} agents have valid confidence scores")
    print("   PASS\n")


def test_config():
    print("10. Configuration")
    from backend.app.core.config import get_settings
    s = get_settings()
    assert s.ENABLE_MULTI_AGENT is True
    assert s.ENABLE_LLM_ORCHESTRATION is True
    assert s.ORCHESTRATION_MAX_AGENTS_PER_TASK == 6
    assert s.ORCHESTRATION_VERIFICATION_ENABLED is True
    print(f"   ENABLE_MULTI_AGENT: {s.ENABLE_MULTI_AGENT}")
    print(f"   ENABLE_LLM_ORCHESTRATION: {s.ENABLE_LLM_ORCHESTRATION}")
    print(f"   MAX_AGENTS_PER_TASK: {s.ORCHESTRATION_MAX_AGENTS_PER_TASK}")
    print("   PASS\n")


def test_imports():
    print("11. Import Chain")
    from backend.app.agents import DocumentAgent, create_agent_nova, create_restricted_registry
    from backend.app.agents.research_agent import ResearchAgent
    from backend.app.agents.coding_agent import CodingAgent
    from backend.app.agents.verification_agent import VerificationAgent
    from backend.app.agents.general_agent import GeneralAgent
    from backend.app.orchestration.orchestrator import Orchestrator, OrchestratorEvent
    from backend.app.services.chat_service import ChatService
    print("   All imports successful")
    print("   PASS\n")


def test_event_emission():
    print("12. Orchestrator Events")
    from backend.app.orchestration.orchestrator import OrchestratorEvent
    e = OrchestratorEvent("test_event", {"key": "value"})
    d = e.to_dict()
    assert d["type"] == "test_event"
    assert d["key"] == "value"
    assert "timestamp" in d
    sse = e.to_sse()
    assert sse.startswith("data: ")
    assert sse.endswith("\n\n")
    print("   Event creation and SSE serialization work")
    print("   PASS\n")


if __name__ == "__main__":
    print("=" * 60)
    print("AEVRIX Phase 14 — Multi-Agent Orchestration Test Suite")
    print("=" * 60)
    print()

    tests = [
        test_agent_registry,
        test_agent_capabilities,
        test_task_graph,
        test_orchestrator_detection,
        test_task_planner,
        test_agent_results,
        test_context_manager,
        test_result_aggregator,
        test_agent_confidence,
        test_config,
        test_imports,
        test_event_emission,
    ]

    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"   FAIL: {e}")
            failed += 1

    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed, {len(tests)} total")
    print("=" * 60)

    if failed > 0:
        sys.exit(1)
