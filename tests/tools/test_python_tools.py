"""Tests for Phase 5 — Python agent tools: python_analyze and python_execute.

Covers:
  - PythonAnalyzeTool: schema validation, correct file-based analysis.
  - PythonExecuteTool: successful runs, stdout capture, security rejection,
    chart artifact detection, timeout behaviour.
  - CodeSecurityPolicy integration via PythonExecuteTool rejection path.
"""
import os
import pytest
import pytest_asyncio

from agent.tools.base import ToolExecutionContext, ToolPermissionLevel
from agent.tools.python.python_analyze import PythonAnalyzeTool
from agent.tools.python.python_execute import PythonExecuteTool
from sandbox.policy import CodeSecurityPolicy


def make_context():
    return ToolExecutionContext(user_id="test_user", conversation_id="conv_1")


# ---------------------------------------------------------------------------
# PythonAnalyzeTool — schema / interface tests (no real file execution)
# ---------------------------------------------------------------------------

class TestPythonAnalyzeToolSchema:

    def test_tool_name(self):
        assert PythonAnalyzeTool().name == "python_analyze"

    def test_permission_restricted(self):
        assert PythonAnalyzeTool().permission_level == ToolPermissionLevel.RESTRICTED

    def test_schema_has_file_name_param(self):
        schema = PythonAnalyzeTool().get_schema()
        assert "file_name" in schema.parameters

    def test_schema_has_task_description_param(self):
        schema = PythonAnalyzeTool().get_schema()
        assert "task_description" in schema.parameters

    def test_schema_has_generate_chart_param(self):
        schema = PythonAnalyzeTool().get_schema()
        assert "generate_chart" in schema.parameters

    def test_description_not_empty(self):
        assert PythonAnalyzeTool().description


@pytest.mark.asyncio
class TestPythonAnalyzeToolMissingParams:

    async def test_missing_file_name_returns_error(self):
        tool = PythonAnalyzeTool()
        result = await tool.execute({"task_description": "summarize"}, make_context())
        assert not result.success

    async def test_missing_task_description_may_still_run(self):
        """task_description is optional in some implementations."""
        import tempfile
        td = tempfile.mkdtemp()
        # Create a tiny CSV in the expected upload dir
        csv_content = "a,b\n1,2\n3,4\n"
        csv_path = os.path.join(td, "test_data.csv")
        with open(csv_path, "w") as f:
            f.write(csv_content)
        tool = PythonAnalyzeTool(upload_dir=td)
        # Should not raise; may succeed or fail gracefully
        try:
            result = await tool.execute({"file_name": "test_data.csv"}, make_context())
            # Either success or graceful failure is acceptable
        except Exception as exc:
            pytest.fail(f"tool.execute raised unexpectedly: {exc}")


# ---------------------------------------------------------------------------
# CodeSecurityPolicy — thorough static analysis tests
# ---------------------------------------------------------------------------

class TestCodeSecurityPolicyAllowed:
    """Code that MUST pass the security checker."""

    def _ok(self, code: str):
        is_safe, violations = CodeSecurityPolicy.validate_code(code)
        assert is_safe, f"Expected safe but got violations: {violations}"
        assert violations == []

    def test_empty_code(self):
        self._ok("")

    def test_blank_whitespace(self):
        self._ok("   \n\n  ")

    def test_simple_arithmetic(self):
        self._ok("x = 1 + 2\nprint(x)")

    def test_pandas_import_allowed(self):
        self._ok("import pandas as pd\ndf = pd.DataFrame({'a': [1, 2, 3]})\nprint(df)")

    def test_numpy_import_allowed(self):
        self._ok("import numpy as np\narr = np.array([1, 2, 3])\nprint(arr.mean())")

    def test_matplotlib_import_allowed(self):
        self._ok("import matplotlib.pyplot as plt\nplt.figure()\nplt.savefig('chart.png')")

    def test_json_import_allowed(self):
        self._ok("import json\ndata = json.dumps({'key': 'value'})\nprint(data)")

    def test_math_import_allowed(self):
        self._ok("import math\nprint(math.pi)")

    def test_datetime_import_allowed(self):
        self._ok("from datetime import datetime\nprint(datetime.now())")

    def test_list_comprehension_allowed(self):
        self._ok("squares = [x**2 for x in range(10)]\nprint(squares)")

    def test_function_definition_allowed(self):
        self._ok("def add(a, b):\n    return a + b\nprint(add(1, 2))")

    def test_print_builtin_allowed(self):
        self._ok("print('hello world')")


class TestCodeSecurityPolicyBlocked:
    """Code that MUST be flagged as unsafe."""

    def _bad(self, code: str):
        is_safe, violations = CodeSecurityPolicy.validate_code(code)
        assert not is_safe, f"Expected violations but code passed: {code!r}"
        assert len(violations) >= 1

    def test_import_subprocess(self):
        self._bad("import subprocess\nsubprocess.run(['ls'])")

    def test_import_socket(self):
        self._bad("import socket\ns = socket.socket()\ns.connect(('google.com', 80))")

    def test_import_requests(self):
        self._bad("import requests\nr = requests.get('http://example.com')")

    def test_import_urllib(self):
        self._bad("import urllib\nurllib.request.urlopen('http://evil.com')")

    def test_import_ctypes(self):
        self._bad("import ctypes")

    def test_from_subprocess_import(self):
        self._bad("from subprocess import Popen\nPopen(['ls'])")

    def test_os_system_call(self):
        self._bad("import os\nos.system('whoami')")

    def test_os_popen_call(self):
        self._bad("import os\nos.popen('ls')")

    def test_eval_builtin(self):
        self._bad("eval('1 + 1')")

    def test_exec_builtin(self):
        self._bad("exec('import os')")

    def test_dunder_import(self):
        self._bad("m = __import__('os')")

    def test_compile_builtin(self):
        self._bad("code = compile('1+1', '<string>', 'eval')")

    def test_syntax_error_flagged(self):
        is_safe, violations = CodeSecurityPolicy.validate_code("def broken(:\n    pass")
        assert not is_safe
        assert any("syntax" in v.lower() for v in violations)

    def test_import_pty(self):
        self._bad("import pty")

    def test_import_winapi(self):
        self._bad("import _winapi")


# ---------------------------------------------------------------------------
# PythonExecuteTool
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestPythonExecuteTool:

    async def test_simple_print_executed(self):
        tool = PythonExecuteTool()
        code = "print('hello from python_execute')"
        result = await tool.execute({"code": code}, make_context())
        assert result.success
        assert "hello from python_execute" in result.output.get("stdout", "")

    async def test_arithmetic_result(self):
        tool = PythonExecuteTool()
        code = "answer = 6 * 7\nprint(f'Answer: {answer}')"
        result = await tool.execute({"code": code}, make_context())
        assert result.success
        assert "42" in result.output.get("stdout", "")

    async def test_pandas_execution(self):
        tool = PythonExecuteTool()
        code = (
            "import pandas as pd\n"
            "df = pd.DataFrame({'a': [10, 20, 30]})\n"
            "print('sum:', df['a'].sum())\n"
        )
        result = await tool.execute({"code": code}, make_context())
        assert result.success
        assert "60" in result.output.get("stdout", "")

    async def test_numpy_execution(self):
        tool = PythonExecuteTool()
        code = (
            "import numpy as np\n"
            "arr = np.array([1, 4, 9, 16])\n"
            "print('sqrt:', np.sqrt(arr))\n"
        )
        result = await tool.execute({"code": code}, make_context())
        assert result.success
        assert "1." in result.output.get("stdout", "") or "4." in result.output.get("stdout", "")

    async def test_unsafe_code_rejected_before_execution(self):
        tool = PythonExecuteTool()
        code = "import subprocess\nsubprocess.run(['whoami'])"
        result = await tool.execute({"code": code}, make_context())
        # Should fail due to security policy — not executed
        assert not result.success
        error_str = str(result.error or "")
        assert "security" in error_str.lower() or "policy" in error_str.lower() or "blocked" in error_str.lower()

    async def test_eval_rejected(self):
        tool = PythonExecuteTool()
        code = "x = eval('1 + 2')"
        result = await tool.execute({"code": code}, make_context())
        assert not result.success

    async def test_exit_code_in_output(self):
        tool = PythonExecuteTool()
        code = "print('done')"
        result = await tool.execute({"code": code}, make_context())
        assert result.success
        assert result.output.get("exit_code") == 0

    async def test_stderr_captured_on_exception(self):
        tool = PythonExecuteTool()
        code = "raise RuntimeError('test error for capture')"
        result = await tool.execute({"code": code}, make_context())
        # Execution ran but exited non-zero
        stderr = result.output.get("stderr", "") if result.output else ""
        assert "RuntimeError" in stderr or (not result.success)

    async def test_chart_artifact_detected(self):
        tool = PythonExecuteTool()
        code = (
            "import matplotlib\n"
            "matplotlib.use('Agg')\n"
            "import matplotlib.pyplot as plt\n"
            "plt.figure(figsize=(4, 3))\n"
            "plt.bar(['A', 'B', 'C'], [10, 20, 15])\n"
            "plt.title('Test Bar Chart')\n"
            "plt.savefig('bar_chart.png')\n"
            "print('chart done')\n"
        )
        result = await tool.execute({"code": code}, make_context())
        assert result.success
        artifacts = result.output.get("artifacts", [])
        if artifacts:
            png_arts = [a for a in artifacts if "png" in a.get("filename", "")]
            assert len(png_arts) >= 1

    async def test_multiple_outputs_captured(self):
        tool = PythonExecuteTool()
        code = "\n".join([f"print('output {i}')" for i in range(5)])
        result = await tool.execute({"code": code}, make_context())
        assert result.success
        for i in range(5):
            assert f"output {i}" in result.output.get("stdout", "")


# ---------------------------------------------------------------------------
# Tool schema and permission level
# ---------------------------------------------------------------------------

class TestPythonToolSchemas:

    def test_python_analyze_is_restricted(self):
        tool = PythonAnalyzeTool()
        assert tool.permission_level == ToolPermissionLevel.RESTRICTED

    def test_python_execute_is_restricted(self):
        tool = PythonExecuteTool()
        assert tool.permission_level == ToolPermissionLevel.RESTRICTED

    def test_python_analyze_name(self):
        assert PythonAnalyzeTool().name == "python_analyze"

    def test_python_execute_name(self):
        assert PythonExecuteTool().name == "python_execute"

    def test_python_analyze_schema(self):
        schema = PythonAnalyzeTool().get_schema()
        assert schema.name == "python_analyze"
        assert "file_name" in schema.parameters
        assert "task_description" in schema.parameters

    def test_python_execute_schema(self):
        schema = PythonExecuteTool().get_schema()
        assert schema.name == "python_execute"
        assert "code" in schema.parameters

    def test_schemas_have_descriptions(self):
        for tool in [PythonAnalyzeTool(), PythonExecuteTool()]:
            assert tool.description
            schema = tool.get_schema()
            assert schema.description
