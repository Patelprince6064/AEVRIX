"""Enhanced Sandbox Policy for Phase 22.

Defines and enforces sandbox execution policies for code execution.
"""
import logging
import os
import re
import tempfile
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger("nova.security.sandbox")


class FilesystemMode(str, Enum):
    READ_ONLY = "read_only"
    ISOLATED = "isolated"
    RESTRICTED = "restricted"
    FULL = "full"


class NetworkPolicy(str, Enum):
    DENY = "deny"
    ALLOWLIST = "allowlist"
    ALLOW_ALL = "allow_all"


class EnvironmentPolicy(str, Enum):
    MINIMAL = "minimal"
    RESTRICTED = "restricted"
    FULL = "full"


@dataclass
class SandboxPolicy:
    """Defines execution constraints for sandboxed code."""
    network_access: NetworkPolicy = NetworkPolicy.DENY
    allowed_domains: List[str] = field(default_factory=list)
    filesystem_mode: FilesystemMode = FilesystemMode.ISOLATED
    cpu_limit: float = 1.0
    memory_limit_mb: int = 512
    timeout_seconds: float = 30.0
    process_limit: int = 10
    file_limit: int = 50
    output_limit_bytes: int = 10 * 1024 * 1024
    environment_policy: EnvironmentPolicy = EnvironmentPolicy.MINIMAL
    allowed_modules: List[str] = field(default_factory=lambda: [
        "math", "json", "csv", "datetime", "collections",
        "itertools", "functools", "operator", "string",
        "textwrap", "re", "statistics", "decimal", "fractions",
        "random", "uuid", "hashlib", "hmac", "base64",
        "io", "os.path", "pathlib", "tempfile", "shutil",
        "pandas", "numpy", "matplotlib", "seaborn",
        "requests", "httpx",
    ])
    blocked_modules: List[str] = field(default_factory=lambda: [
        "subprocess", "os.system", "os.popen", "os.exec",
        "sys.modules", "ctypes", "importlib", "codecs",
        "marshal", "pickle", "shelve", "sqlite3",
        "socket", "http.server", "xmlrpc", "ftplib",
        "smtplib", "telnetlib", "uuid", "webbrowser",
    ])
    blocked_builtins: List[str] = field(default_factory=lambda: [
        "eval", "exec", "compile", "__import__",
        "globals", "locals", "vars", "dir",
        "breakpoint", "exit", "quit",
    ])

    def to_dict(self) -> Dict[str, Any]:
        return {
            "network_access": self.network_access.value,
            "allowed_domains": self.allowed_domains,
            "filesystem_mode": self.filesystem_mode.value,
            "cpu_limit": self.cpu_limit,
            "memory_limit_mb": self.memory_limit_mb,
            "timeout_seconds": self.timeout_seconds,
            "process_limit": self.process_limit,
            "file_limit": self.file_limit,
            "output_limit_bytes": self.output_limit_bytes,
            "environment_policy": self.environment_policy.value,
        }


# Predefined policies
DEFAULT_SANDBOX = SandboxPolicy()

HIGH_SECURITY_SANDBOX = SandboxPolicy(
    network_access=NetworkPolicy.DENY,
    filesystem_mode=FilesystemMode.READ_ONLY,
    cpu_limit=0.5,
    memory_limit_mb=256,
    timeout_seconds=15.0,
    process_limit=5,
    file_limit=10,
    output_limit_bytes=5 * 1024 * 1024,
    environment_policy=EnvironmentPolicy.MINIMAL,
)

NETWORK_SANDBOX = SandboxPolicy(
    network_access=NetworkPolicy.ALLOWLIST,
    allowed_domains=["api.example.com"],
    filesystem_mode=FilesystemMode.ISOLATED,
    cpu_limit=1.0,
    memory_limit_mb=512,
    timeout_seconds=30.0,
)

UNTRUSTED_SANDBOX = SandboxPolicy(
    network_access=NetworkPolicy.DENY,
    filesystem_mode=FilesystemMode.READ_ONLY,
    cpu_limit=0.25,
    memory_limit_mb=128,
    timeout_seconds=10.0,
    process_limit=2,
    file_limit=5,
    output_limit_bytes=1 * 1024 * 1024,
    environment_policy=EnvironmentPolicy.MINIMAL,
)


class SandboxPolicyValidator:
    """Validates code against sandbox policy before execution."""

    def __init__(self, policy: Optional[SandboxPolicy] = None):
        self._policy = policy or DEFAULT_SANDBOX

    def validate_code(self, code: str) -> tuple:
        violations = []

        for builtin in self._policy.blocked_builtins:
            pattern = rf'\b{re.escape(builtin)}\s*\('
            if re.search(pattern, code):
                violations.append(f"Blocked builtin: {builtin}")

        for module in self._policy.blocked_modules:
            patterns = [
                rf'import\s+{re.escape(module)}',
                rf'from\s+{re.escape(module)}\s+import',
                rf'__import__\s*\(\s*["\']?{re.escape(module)}',
            ]
            for pattern in patterns:
                if re.search(pattern, code):
                    violations.append(f"Blocked module: {module}")

        dangerous_patterns = [
            (r'os\.system\s*\(', "os.system() blocked"),
            (r'os\.popen\s*\(', "os.popen() blocked"),
            (r'os\.exec', "os.exec*() blocked"),
            (r'subprocess\.', "subprocess access blocked"),
            (r'__import__\s*\(', "__import__() blocked"),
            (r'eval\s*\(', "eval() blocked"),
            (r'exec\s*\(', "exec() blocked"),
            (r'compile\s*\(', "compile() blocked"),
            (r'open\s*\(\s*["\']/', "Absolute path access blocked"),
            (r'\.\./', "Path traversal blocked"),
            (r'pathlib.*\.\.', "Path traversal blocked"),
        ]

        for pattern, msg in dangerous_patterns:
            if re.search(pattern, code):
                violations.append(msg)

        if self._policy.network_access == NetworkPolicy.DENY:
            network_patterns = [
                (r'requests\.', "Network access blocked"),
                (r'urllib\.', "Network access blocked"),
                (r'http\.client', "Network access blocked"),
                (r'socket\.', "Socket access blocked"),
                (r'aiohttp\.', "Network access blocked"),
                (r'httpx\.', "Network access blocked"),
            ]
            for pattern, msg in network_patterns:
                if re.search(pattern, code):
                    violations.append(msg)

        return len(violations) == 0, violations

    def create_isolated_workspace(self, execution_id: str) -> str:
        workspace = os.path.join(tempfile.gettempdir(), "aevrix_sandbox", execution_id)
        os.makedirs(workspace, exist_ok=True)

        if self._policy.filesystem_mode == FilesystemMode.READ_ONLY:
            os.chmod(workspace, 0o555)
        elif self._policy.filesystem_mode == FilesystemMode.ISOLATED:
            os.chmod(workspace, 0o700)

        return workspace

    def build_restricted_env(self) -> Dict[str, str]:
        if self._policy.environment_policy == EnvironmentPolicy.MINIMAL:
            return {
                "PATH": "/usr/bin:/bin",
                "HOME": "/tmp",
                "LANG": "en_US.UTF-8",
                "LC_ALL": "C.UTF-8",
                "PYTHONDONTWRITEBYTECODE": "1",
            }
        elif self._policy.environment_policy == EnvironmentPolicy.RESTRICTED:
            safe_keys = {"PATH", "HOME", "LANG", "LC_ALL", "PYTHONDONTWRITEBYTECODE", "TMPDIR"}
            return {k: v for k, v in os.environ.items() if k in safe_keys}
        else:
            return dict(os.environ)


def get_sandbox_policy_for_context(
    risk_level: str = "medium",
    user_role: str = "user",
    mission_id: Optional[str] = None,
) -> SandboxPolicy:
    if risk_level == "critical" or user_role not in ("user", "admin"):
        return HIGH_SECURITY_SANDBOX

    if risk_level == "high":
        return SandboxPolicy(
            network_access=NetworkPolicy.DENY,
            filesystem_mode=FilesystemMode.ISOLATED,
            cpu_limit=0.75,
            memory_limit_mb=384,
            timeout_seconds=20.0,
            process_limit=5,
        )

    return DEFAULT_SANDBOX
