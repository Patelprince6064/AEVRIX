"""Tests for EvidenceCollector and provenance indexing."""
from backend.app.evaluation.evidence import EvidenceCollector
from backend.app.evaluation.models import EvidenceType


def test_evidence_collector():
    collector = EvidenceCollector()

    # Add tool result
    ev1 = collector.add_tool_result("web_search", {"query": "python"}, {"results": [{"url": "https://python.org"}]}, success=True)
    assert ev1.evidence_type == EvidenceType.TOOL_RESULT
    assert ev1.confidence == 0.95

    # Add calculation result
    ev2 = collector.add_calculation_result("10 * 20", 200, is_verified=True)
    assert ev2.evidence_type == EvidenceType.CALCULATION
    assert ev2.confidence == 1.0

    # Add code execution output
    ev3 = collector.add_code_execution_output("print('Hello')", "Hello\n", "", exit_code=0)
    assert ev3.evidence_type == EvidenceType.CODE_OUTPUT
    assert ev3.confidence == 1.0

    # Ingest from observations
    obs = [
        {"tool_name": "web_search", "output": {"results": [{"url": "https://test.com", "title": "Test", "snippet": "Test snippet"}]}},
        {"tool_name": "run_python_code", "output": {"code": "x=1", "stdout": "1\n", "stderr": "", "exit_code": 0}},
    ]
    collector.populate_from_observations(obs)

    assert len(collector.evidence_list) >= 5
    web_evs = collector.find_by_type(EvidenceType.WEB_SOURCE)
    assert len(web_evs) >= 1
    assert "https://test.com" in web_evs[0].source
