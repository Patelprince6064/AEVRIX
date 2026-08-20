"""Tests for Phase 5 — Python sandbox: AST policy, runner, and artifact generation.

Covers:
  - CodeSecurityPolicy: allowed code, forbidden modules, dangerous builtins,
    os.system-style calls, syntax errors.
  - SandboxRunner / SandboxManager: successful execution, stdout capture,
    timeout enforcement, chart PNG artifact detection.
"""
import asyncio
import os
import tempfile

import pytest
import pytest_asyncio

from sandbox.policy import CodeSecurityPolicy, SecurityPolicyViolation
from sandbox.manager import SandboxManager
from sandbox.limits import SandboxLimits


# ---------------------------------------------------------------------------
# CodeSecurityPolicy — static AST analysis tests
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

    def test_class_definition_allowed(self):
        self._ok("class Point:\n    def __init__(self, x, y):\n        self.x = x\n        self.y = y\np = Point(1, 2)")

    def test_print_builtin_allowed(self):
        self._ok("print('hello world')")

    def test_len_builtin_allowed(self):
        self._ok("lst = [1, 2, 3]\nprint(len(lst))")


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

    def test_from_os_import(self):
        # os itself not blocked but os.system calls are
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
# SandboxManager — integration tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestSandboxManagerExecution:

    @pytest_asyncio.fixture(autouse=True)
    async def setup_manager(self, tmp_path):
        self.artifacts_dir = str(tmp_path / "generated")
        os.makedirs(self.artifacts_dir, exist_ok=True)
        limits = SandboxLimits(timeout_seconds=15)
        self.manager = SandboxManager(
            limits=limits,
            generated_artifacts_dir=self.artifacts_dir,
        )

    async def test_simple_print_captured(self):
        code = "print('hello from sandbox')"
        result, artifacts = await self.manager.run_code(code)
        assert result.stdout is not None
        assert "hello from sandbox" in result.stdout

    async def test_arithmetic_result(self):
        code = "x = 6 * 7\nprint(f'The answer is {x}')"
        result, _ = await self.manager.run_code(code)
        assert "42" in result.stdout

    async def test_pandas_dataframe(self):
        code = (
            "import pandas as pd\n"
            "df = pd.DataFrame({'a': [1, 2, 3], 'b': [4, 5, 6]})\n"
            "print(df.describe())\n"
        )
        result, _ = await self.manager.run_code(code)
        assert result.exit_code == 0
        assert result.stdout.strip() != ""

    async def test_numpy_computation(self):
        code = (
            "import numpy as np\n"
            "arr = np.arange(1, 11)\n"
            "print('mean:', arr.mean())\n"
            "print('std:', arr.std())\n"
        )
        result, _ = await self.manager.run_code(code)
        assert result.exit_code == 0
        assert "mean" in result.stdout

    async def test_matplotlib_chart_artifact(self):
        code = (
            "import matplotlib\n"
            "matplotlib.use('Agg')\n"
            "import matplotlib.pyplot as plt\n"
            "plt.figure()\n"
            "plt.plot([1, 2, 3], [4, 5, 6])\n"
            "plt.title('Test Chart')\n"
            "plt.savefig('chart.png')\n"
            "print('chart saved')\n"
        )
        result, artifacts = await self.manager.run_code(code)
        assert result.exit_code == 0
        # Artifacts list should contain the PNG
        if artifacts:
            png_arts = [a for a in artifacts if a["filename"].endswith(".png")]
            assert len(png_arts) >= 1
            # File must actually exist on disk
            for art in png_arts:
                assert os.path.exists(art["storage_path"])

    async def test_stderr_captured_on_error(self):
        code = "raise ValueError('intentional error for test')"
        result, _ = await self.manager.run_code(code)
        assert result.exit_code != 0
        assert result.stderr is not None
        assert "ValueError" in result.stderr or "intentional error" in result.stderr

    async def test_exit_code_zero_on_success(self):
        code = "x = 1\nprint(x)"
        result, _ = await self.manager.run_code(code)
        assert result.exit_code == 0

    async def test_multiple_prints(self):
        lines = [f"print('line {i}')" for i in range(5)]
        code = "\n".join(lines)
        result, _ = await self.manager.run_code(code)
        assert result.exit_code == 0
        for i in range(5):
            assert f"line {i}" in result.stdout


# ---------------------------------------------------------------------------
# SandboxManager — timeout enforcement
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestSandboxManagerTimeout:

    async def test_timeout_kills_long_running_code(self):
        """Code that sleeps longer than the timeout must be terminated."""
        import tempfile
        td = tempfile.mkdtemp()
        limits = SandboxLimits(timeout_seconds=3)
        manager = SandboxManager(limits=limits, generated_artifacts_dir=td)

        code = "import time\ntime.sleep(60)\nprint('should never print')"
        result, _ = await manager.run_code(code, timeout_seconds=3)

        assert result.timed_out is True or result.exit_code != 0

    async def test_fast_code_completes_before_timeout(self):
        import tempfile
        td = tempfile.mkdtemp()
        limits = SandboxLimits(timeout_seconds=10)
        manager = SandboxManager(limits=limits, generated_artifacts_dir=td)

        code = "print('fast!')"
        result, _ = await manager.run_code(code)
        assert result.exit_code == 0
        assert "fast!" in result.stdout


# ---------------------------------------------------------------------------
# Security policy — blocked code rejected before execution
# ---------------------------------------------------------------------------

class TestPolicyBlocksExecution:
    """Verify that the security policy correctly rejects known-bad patterns."""

    def test_subprocess_policy_violation(self):
        code = "import subprocess\nsubprocess.run(['whoami'])"
        is_safe, violations = CodeSecurityPolicy.validate_code(code)
        assert not is_safe
        assert len(violations) > 0

    def test_safe_code_no_violation(self):
        code = "import pandas as pd\nprint(pd.__version__)"
        is_safe, violations = CodeSecurityPolicy.validate_code(code)
        assert is_safe
        assert violations == []
