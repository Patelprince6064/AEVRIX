"""Regression tests for artifact idempotency, JSON repair, and mission retry fixes."""
import asyncio
import json
import os
import sys
import tempfile
import pytest

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from agent.tools.artifacts.generate_document import GenerateDocumentTool
from backend.app.services.artifact_service import ArtifactService
from backend.app.artifacts.base import (
    ArtifactFormat, ArtifactStatus, ArtifactMetadata,
    ArtifactContent, DocumentSection, EXTENSIONS,
)
from backend.app.mission.service import MissionService
from backend.app.mission.models import TaskStatus


# ── JSON Repair Tests ────────────────────────────────────────────────────────


class TestJsonRepair:
    """Test that malformed JSON from LLM output is repaired."""

    def setup_method(self):
        self.tool = GenerateDocumentTool()

    def test_valid_json_passthrough(self):
        raw = '[{"title": "Intro", "content": "Hello", "level": 1}]'
        result = self.tool._repair_json(raw)
        assert result is not None
        assert len(result) == 1
        assert result[0]["title"] == "Intro"

    def test_trailing_comma(self):
        raw = '[{"title": "Intro", "content": "Hello",},]'
        result = self.tool._repair_json(raw)
        assert result is not None
        assert result[0]["title"] == "Intro"

    def test_single_quotes(self):
        raw = "[{'title': 'Intro', 'content': 'Hello'}]"
        result = self.tool._repair_json(raw)
        assert result is not None
        assert result[0]["title"] == "Intro"

    def test_markdown_code_fences(self):
        raw = '```json\n[{"title": "Intro", "content": "Hello"}]\n```'
        result = self.tool._repair_json(raw)
        assert result is not None
        assert result[0]["title"] == "Intro"

    def test_javascript_comments(self):
        raw = '[{"title": "Intro", "content": "Hello"}] // comment'
        result = self.tool._repair_json(raw)
        assert result is not None
        assert result[0]["title"] == "Intro"

    def test_block_comments(self):
        raw = '/* comment */ [{"title": "Intro", "content": "Hello"}]'
        result = self.tool._repair_json(raw)
        assert result is not None
        assert result[0]["title"] == "Intro"

    def test_empty_string_returns_none(self):
        assert self.tool._repair_json("") is None
        assert self.tool._repair_json(None) is None

    def test_completely_invalid_returns_none(self):
        assert self.tool._repair_json("not json at all {{{") is None

    def test_nested_objects(self):
        raw = '[{"title": "S1", "content": "C1", "tables": [["H1","H2"],["A","B"]]}]'
        result = self.tool._repair_json(raw)
        assert result is not None
        assert result[0]["tables"][0] == ["H1", "H2"]

    def test_trailing_comma_nested(self):
        raw = '[{"title": "S1", "content": "C1", "lists": [["a","b",],],},]'
        result = self.tool._repair_json(raw)
        assert result is not None
        assert result[0]["lists"][0] == ["a", "b"]


# ── Artifact Idempotency Tests ──────────────────────────────────────────────


class TestArtifactIdempotency:
    """Test that duplicate artifact generation is prevented."""

    def test_content_hash_deterministic(self):
        data1 = {"format": "pdf", "title": "Report", "sections": [{"title": "S1", "content": "C1"}]}
        data2 = {"format": "pdf", "title": "Report", "sections": [{"title": "S1", "content": "C1"}]}
        hash1 = ArtifactService._compute_content_hash(data1)
        hash2 = ArtifactService._compute_content_hash(data2)
        assert hash1 == hash2

    def test_content_hash_differs_on_title(self):
        data1 = {"format": "pdf", "title": "Report A", "sections": []}
        data2 = {"format": "pdf", "title": "Report B", "sections": []}
        assert ArtifactService._compute_content_hash(data1) != ArtifactService._compute_content_hash(data2)

    def test_content_hash_differs_on_sections(self):
        data1 = {"format": "pdf", "title": "Report", "sections": [{"title": "S1"}]}
        data2 = {"format": "pdf", "title": "Report", "sections": [{"title": "S2"}]}
        assert ArtifactService._compute_content_hash(data1) != ArtifactService._compute_content_hash(data2)

    @pytest.mark.asyncio
    async def test_tool_idempotency_returns_existing(self):
        """When an artifact with same title+format exists, tool returns it without regenerating."""
        tool = GenerateDocumentTool()

        # Mock _find_existing_artifact to return a match
        tool._find_existing_artifact = lambda uid, title, fmt: {
            "artifact_id": "existing-id",
            "filename": "existing.pdf",
            "size_bytes": 1024,
        }

        result = await tool.execute({
            "format": "pdf",
            "title": "Test Report",
        })
        assert result.success is True
        assert result.output.get("idempotent") is True
        assert result.output["artifact_id"] == "existing-id"


# ── Mission Retry Tests ─────────────────────────────────────────────────────


class TestMissionReadyTasks:
    """Test that _get_ready_tasks includes READY status tasks."""

    def test_ready_tasks_includes_ready_status(self):
        """Tasks reset to READY after failure must be picked up."""
        # Create mock tasks
        class MockTask:
            def __init__(self, id, status, deps=None):
                self.id = id
                self.status = status
                self.dependencies_json = json.dumps(deps or [])
                self.step_number = 1

        tasks = [
            MockTask("t1", "completed"),
            MockTask("t2", "ready", deps=["t1"]),
            MockTask("t3", "pending", deps=["t2"]),
        ]

        service = MissionService()
        ready = service._get_ready_tasks(tasks)
        assert len(ready) == 1
        assert ready[0].id == "t2"

    def test_ready_tasks_excludes_running(self):
        class MockTask:
            def __init__(self, id, status, deps=None):
                self.id = id
                self.status = status
                self.dependencies_json = json.dumps(deps or [])
                self.step_number = 1

        tasks = [
            MockTask("t1", "completed"),
            MockTask("t2", "running", deps=["t1"]),
        ]

        service = MissionService()
        ready = service._get_ready_tasks(tasks)
        assert len(ready) == 0

    def test_ready_tasks_excludes_failed(self):
        class MockTask:
            def __init__(self, id, status, deps=None):
                self.id = id
                self.status = status
                self.dependencies_json = json.dumps(deps or [])
                self.step_number = 1

        tasks = [
            MockTask("t1", "completed"),
            MockTask("t2", "failed", deps=["t1"]),
        ]

        service = MissionService()
        ready = service._get_ready_tasks(tasks)
        assert len(ready) == 0

    def test_ready_tasks_unblocked_deps(self):
        """A READY task whose deps are all completed should be returned."""
        class MockTask:
            def __init__(self, id, status, deps=None, step=1):
                self.id = id
                self.status = status
                self.dependencies_json = json.dumps(deps or [])
                self.step_number = step

        tasks = [
            MockTask("t1", "completed", step=1),
            MockTask("t2", "completed", step=2),
            MockTask("t3", "ready", deps=["t1", "t2"], step=3),
        ]

        service = MissionService()
        ready = service._get_ready_tasks(tasks)
        assert len(ready) == 1
        assert ready[0].id == "t3"


# ── Duplicate Artifact Prevention Tests ──────────────────────────────────────


class TestDuplicateArtifactPrevention:
    """Test that the generate-stream endpoint doesn't pre-create DB records."""

    def test_stream_endpoint_no_pre_creation(self):
        """The generate-stream endpoint should not create a DB record before generation."""
        import inspect
        from backend.app.api.routes.artifacts import generate_artifact_stream
        source = inspect.getsource(generate_artifact_stream)
        # Should NOT have the old pre-creation pattern
        assert "artifact_db = ArtifactDB(" not in source, (
            "generate-stream should not pre-create ArtifactDB records"
        )


# ── Integration: Full Pipeline Test ─────────────────────────────────────────


class TestFullPipelineIntegration:
    """Test the complete artifact generation pipeline."""

    @pytest.mark.asyncio
    async def test_idempotency_returns_existing(self):
        """When _find_existing_artifact returns a match, execute returns early with idempotent=True."""
        from agent.tools.result import ToolResult

        tool = GenerateDocumentTool()
        tool._find_existing_artifact = lambda uid, title, fmt: {
            "artifact_id": "existing-id",
            "filename": "report.pdf",
            "size_bytes": 512,
        }

        result = await tool.execute({"format": "pdf", "title": "Report"})
        assert result.success is True
        assert result.output.get("idempotent") is True
        assert result.output["artifact_id"] == "existing-id"

    @pytest.mark.asyncio
    async def test_content_hash_in_idempotent_result(self):
        """ArtifactService stores content hash for idempotency matching."""
        data1 = {"format": "pdf", "title": "Test", "sections": []}
        data2 = {"format": "pdf", "title": "Test", "sections": []}
        h1 = ArtifactService._compute_content_hash(data1)
        h2 = ArtifactService._compute_content_hash(data2)
        assert h1 == h2
        # Verify it's a valid hex string of expected length
        assert len(h1) == 32
        assert all(c in "0123456789abcdef" for c in h1)
