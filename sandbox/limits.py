"""Resource Limits and Safety Boundaries for Code Execution."""
from dataclasses import dataclass


@dataclass
class SandboxLimits:
    """Resource constraints for sandboxed code execution."""
    timeout_seconds: float = 30.0
    memory_limit_mb: int = 512
    cpu_limit: int = 1
    max_output_size_bytes: int = 10 * 1024 * 1024  # 10 MB
    max_stdout_chars: int = 50000
    max_stderr_chars: int = 20000
    max_files_created: int = 20
    allow_network: bool = False
