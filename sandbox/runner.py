"""Isolated Sandbox Process Runner with Timeout and Output Extraction."""
import asyncio
import os
import sys
import time
from typing import Any, Dict, List, Optional

from sandbox.limits import SandboxLimits
from sandbox.policy import CodeSecurityPolicy, SecurityPolicyViolation
from sandbox.filesystem import SandboxWorkspace


class ExecutionResult:
    """Detailed result of a sandboxed code execution."""

    def __init__(
        self,
        success: bool,
        exit_code: int,
        stdout: str,
        stderr: str,
        duration_ms: float,
        generated_files: List[str],
        error_code: Optional[str] = None,
        error_message: Optional[str] = None,
    ):
        self.success = success
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
        self.duration_ms = duration_ms
        self.generated_files = generated_files
        self.error_code = error_code
        self.error_message = error_message

    @property
    def timed_out(self) -> bool:
        return self.error_code == "EXECUTION_TIMEOUT" or self.exit_code == -2

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": self.success,
            "exit_code": self.exit_code,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "duration_ms": self.duration_ms,
            "timed_out": self.timed_out,
            "generated_files": [os.path.basename(f) for f in self.generated_files],
            "error": {
                "code": self.error_code,
                "message": self.error_message,
            } if self.error_code else None,
        }


class SandboxRunner:
    """Executes Python code in an isolated sub-environment."""

    def __init__(self, limits: Optional[SandboxLimits] = None):
        self.limits = limits or SandboxLimits()

    def _build_sterile_environment(self) -> Dict[str, str]:
        """Construct an environment stripped of host secrets, credentials, and tokens."""
        sterile_env = {}
        # Keep basic Python and system paths for process and standard library functionality
        for key in (
            "PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PYTHONPATH",
            "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "APPDATA", "LOCALAPPDATA", "HOME"
        ):
            if key in os.environ:
                sterile_env[key] = os.environ[key]

        # Explicitly configure Matplotlib headless backend
        sterile_env["MPLBACKEND"] = "Agg"
        sterile_env["PYTHONUNBUFFERED"] = "1"
        sterile_env["PYTHONDONTWRITEBYTECODE"] = "1"

        return sterile_env

    async def execute(
        self,
        code: str,
        input_files: Optional[List[str]] = None,
        timeout_seconds: Optional[float] = None,
    ) -> ExecutionResult:
        """Run code inside a disposable sandbox workspace."""
        timeout = timeout_seconds or self.limits.timeout_seconds

        # 1. Static AST Security Policy Validation
        is_safe, violations = CodeSecurityPolicy.validate_code(code)
        if not is_safe:
            return ExecutionResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr="\n".join(violations),
                duration_ms=0.0,
                generated_files=[],
                error_code="SECURITY_POLICY_VIOLATION",
                error_message="; ".join(violations),
            )

        workspace = SandboxWorkspace()
        start_time = time.perf_counter()

        try:
            # 2. Provision input files into workspace
            if input_files:
                for f_path in input_files:
                    if os.path.exists(f_path):
                        workspace.provision_file(f_path)

            # 3. Write execution script
            script_path = workspace.write_script(code)

            # 4. Spawn isolated child process
            sterile_env = self._build_sterile_environment()

            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                script_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=workspace.workspace_dir,
                env=sterile_env,
            )

            try:
                stdout_bytes, stderr_bytes = await asyncio.wait_for(
                    proc.communicate(),
                    timeout=timeout,
                )
                duration_ms = (time.perf_counter() - start_time) * 1000.0
                exit_code = proc.returncode or 0

                stdout_str = stdout_bytes.decode("utf-8", errors="replace")[:self.limits.max_stdout_chars]
                stderr_str = stderr_bytes.decode("utf-8", errors="replace")[:self.limits.max_stderr_chars]

                # 5. Collect generated files (charts, output tables)
                gen_files = workspace.collect_generated_files()

                success = exit_code == 0
                error_code = None
                error_msg = None
                if not success:
                    error_code = "RUNTIME_ERROR"
                    error_msg = stderr_str.strip() or f"Process exited with code {exit_code}"

                return ExecutionResult(
                    success=success,
                    exit_code=exit_code,
                    stdout=stdout_str,
                    stderr=stderr_str,
                    duration_ms=duration_ms,
                    generated_files=gen_files,
                    error_code=error_code,
                    error_message=error_msg,
                )

            except asyncio.TimeoutError:
                duration_ms = (time.perf_counter() - start_time) * 1000.0
                try:
                    proc.kill()
                    await proc.wait()
                except Exception:
                    pass

                return ExecutionResult(
                    success=False,
                    exit_code=-2,
                    stdout="",
                    stderr=f"Execution timed out after {timeout} seconds.",
                    duration_ms=duration_ms,
                    generated_files=[],
                    error_code="EXECUTION_TIMEOUT",
                    error_message=f"Code execution exceeded the allowed timeout of {timeout}s.",
                )

        finally:
            # We preserve generated files before cleanup in SandboxManager
            pass
