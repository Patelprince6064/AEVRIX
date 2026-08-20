"""Tests for Phase 5 — File agent tools: file_list, file_info, file_read,
file_search, and file_delete.

All tests use a temporary upload directory to avoid touching real uploads.
"""
import os
import tempfile
import pytest
import pytest_asyncio

from agent.tools.base import ToolExecutionContext, ToolPermissionLevel
from agent.tools.files.file_list import FileListTool
from agent.tools.files.file_info import FileInfoTool
from agent.tools.files.file_read import FileReadTool
from agent.tools.files.file_search import FileSearchTool
from agent.tools.files.file_delete import FileDeleteTool


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def upload_dir(tmp_path):
    """Create a temporary upload directory with sample files."""
    d = tmp_path / "uploads"
    d.mkdir()

    # Create sample files
    (d / "report.txt").write_text("This is the annual report.\nRevenue: $1M\nProfit: $100K\n")
    (d / "data.csv").write_text("name,age,city\nAlice,30,NYC\nBob,25,LA\n")
    (d / "config.json").write_text('{"version": "5.0", "feature": "files"}')
    (d / "readme.md").write_text("# NOVA Agent\n\nPhase 5 adds file support.\n")

    return str(d)


def make_context():
    return ToolExecutionContext(user_id="test_user", conversation_id="conv_1")


# ---------------------------------------------------------------------------
# FileListTool
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestFileListTool:

    async def test_lists_all_files(self, upload_dir):
        tool = FileListTool(upload_dir=upload_dir)
        result = await tool.execute({}, make_context())
        assert result.success
        assert result.output["total_files"] == 4

    async def test_filter_by_csv(self, upload_dir):
        tool = FileListTool(upload_dir=upload_dir)
        result = await tool.execute({"filter_type": "csv"}, make_context())
        assert result.success
        files = result.output["files"]
        assert result.output["total_files"] == 1
        assert files[0]["type"] == "csv"

    async def test_filter_by_txt(self, upload_dir):
        tool = FileListTool(upload_dir=upload_dir)
        result = await tool.execute({"filter_type": "txt"}, make_context())
        assert result.success
        assert result.output["total_files"] == 1

    async def test_filter_no_match_empty(self, upload_dir):
        tool = FileListTool(upload_dir=upload_dir)
        result = await tool.execute({"filter_type": "xlsx"}, make_context())
        assert result.success
        assert result.output["total_files"] == 0

    async def test_empty_upload_dir_returns_zero(self, tmp_path):
        empty = tmp_path / "empty"
        empty.mkdir()
        tool = FileListTool(upload_dir=str(empty))
        result = await tool.execute({}, make_context())
        assert result.success
        assert result.output["total_files"] == 0

    async def test_nonexistent_upload_dir(self, tmp_path):
        tool = FileListTool(upload_dir=str(tmp_path / "no_such_dir"))
        result = await tool.execute({}, make_context())
        assert result.success
        assert result.output["total_files"] == 0

    async def test_size_formatted_present(self, upload_dir):
        tool = FileListTool(upload_dir=upload_dir)
        result = await tool.execute({}, make_context())
        for f in result.output["files"]:
            assert "size_formatted" in f
            assert "KB" in f["size_formatted"] or "MB" in f["size_formatted"]


# ---------------------------------------------------------------------------
# FileInfoTool
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestFileInfoTool:

    async def test_info_existing_file(self, upload_dir):
        tool = FileInfoTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "report.txt"}, make_context())
        assert result.success
        info = result.output
        assert info["filename"] == "report.txt"
        assert info["size_bytes"] > 0
        # file_type is returned (not 'extension')
        assert "file_type" in info

    async def test_info_nonexistent_file(self, upload_dir):
        tool = FileInfoTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "ghost.pdf"}, make_context())
        assert not result.success

    async def test_info_path_traversal_blocked(self, upload_dir):
        tool = FileInfoTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "../../etc/passwd"}, make_context())
        # Must fail — path traversal should be blocked
        assert not result.success

    async def test_info_csv_has_metadata(self, upload_dir):
        tool = FileInfoTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "data.csv"}, make_context())
        assert result.success
        assert result.output["file_type"] == "csv"


# ---------------------------------------------------------------------------
# FileReadTool
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestFileReadTool:

    async def test_read_txt_file(self, upload_dir):
        tool = FileReadTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "report.txt"}, make_context())
        assert result.success
        assert "Revenue" in result.output.get("content", "")

    async def test_read_json_file(self, upload_dir):
        tool = FileReadTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "config.json"}, make_context())
        assert result.success
        content = result.output.get("content", "")
        assert "version" in content or "5.0" in content

    async def test_read_nonexistent_file_fails(self, upload_dir):
        tool = FileReadTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "missing.txt"}, make_context())
        assert not result.success

    async def test_read_path_traversal_blocked(self, upload_dir):
        tool = FileReadTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "../../secret.env"}, make_context())
        assert not result.success

    async def test_read_max_chars_truncates(self, upload_dir):
        # Write a large file
        large = os.path.join(upload_dir, "large.txt")
        with open(large, "w") as f:
            f.write("x" * 100_000)
        tool = FileReadTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "large.txt", "max_characters": 1000}, make_context())
        assert result.success
        content = result.output.get("content", "")
        assert len(content) <= 1100  # allow small metadata overhead


# ---------------------------------------------------------------------------
# FileSearchTool
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestFileSearchTool:

    async def test_search_finds_match_in_txt(self, upload_dir):
        tool = FileSearchTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "report.txt", "query": "Revenue"}, make_context())
        assert result.success
        snippets = result.output.get("snippets", [])
        assert len(snippets) >= 1

    async def test_search_no_match_returns_empty(self, upload_dir):
        tool = FileSearchTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "report.txt", "query": "xylophone_not_here"}, make_context())
        assert result.success
        snippets = result.output.get("snippets", [])
        assert snippets == []

    async def test_search_in_csv(self, upload_dir):
        tool = FileSearchTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "data.csv", "query": "Alice"}, make_context())
        assert result.success
        snippets = result.output.get("snippets", [])
        assert len(snippets) >= 1

    async def test_search_nonexistent_file_fails(self, upload_dir):
        tool = FileSearchTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "ghost.txt", "query": "test"}, make_context())
        assert not result.success

    async def test_search_path_traversal_blocked(self, upload_dir):
        tool = FileSearchTool(upload_dir=upload_dir)
        # Path traversal: basename extracts just filename, which won't exist
        result = await tool.execute({"file_path_or_id": "../../etc/passwd", "query": "root"}, make_context())
        # Either fails (file not found) or is blocked — not result.success
        assert not result.success

    async def test_search_case_insensitive(self, upload_dir):
        tool = FileSearchTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "report.txt", "query": "revenue"}, make_context())
        assert result.success
        snippets = result.output.get("snippets", [])
        assert len(snippets) >= 1

    async def test_search_matches_found_count(self, upload_dir):
        tool = FileSearchTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "report.txt", "query": "Revenue"}, make_context())
        assert result.success
        assert result.output.get("matches_found", 0) >= 1


# ---------------------------------------------------------------------------
# FileDeleteTool
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestFileDeleteTool:

    async def test_delete_existing_file(self, upload_dir):
        target = os.path.join(upload_dir, "readme.md")
        assert os.path.exists(target)
        tool = FileDeleteTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "readme.md"}, make_context())
        assert result.success
        assert not os.path.exists(target)

    async def test_delete_nonexistent_file_fails(self, upload_dir):
        tool = FileDeleteTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "nonexistent.txt"}, make_context())
        assert not result.success

    async def test_delete_path_traversal_blocked(self, upload_dir):
        tool = FileDeleteTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "../../important_file.txt"}, make_context())
        assert not result.success

    async def test_delete_confirmation_in_output(self, upload_dir):
        tool = FileDeleteTool(upload_dir=upload_dir)
        result = await tool.execute({"file_path_or_id": "config.json"}, make_context())
        assert result.success
        output_str = str(result.output)
        assert "config.json" in output_str or "deleted" in output_str.lower()


# ---------------------------------------------------------------------------
# Tool schema and permission level verification
# ---------------------------------------------------------------------------

class TestToolSchemas:

    def test_file_list_is_safe(self):
        tool = FileListTool()
        assert tool.permission_level == ToolPermissionLevel.SAFE

    def test_file_info_is_safe(self):
        tool = FileInfoTool()
        assert tool.permission_level == ToolPermissionLevel.SAFE

    def test_file_read_is_safe(self):
        tool = FileReadTool()
        assert tool.permission_level == ToolPermissionLevel.SAFE

    def test_file_search_is_safe(self):
        tool = FileSearchTool()
        assert tool.permission_level == ToolPermissionLevel.SAFE

    def test_file_delete_is_restricted(self):
        tool = FileDeleteTool()
        assert tool.permission_level == ToolPermissionLevel.RESTRICTED

    def test_tool_names_correct(self):
        assert FileListTool().name == "file_list"
        assert FileInfoTool().name == "file_info"
        assert FileReadTool().name == "file_read"
        assert FileSearchTool().name == "file_search"
        assert FileDeleteTool().name == "file_delete"

    def test_schemas_have_required_fields(self):
        for ToolClass in [FileListTool, FileInfoTool, FileReadTool, FileSearchTool, FileDeleteTool]:
            tool = ToolClass()
            schema = tool.get_schema()
            assert schema.name == tool.name
            assert schema.description
            assert schema.parameters  # must have at least one parameter
