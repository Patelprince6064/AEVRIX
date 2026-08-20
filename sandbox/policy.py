"""AST Static Code Security Policy and Forbidden Operation Detection."""
import ast
import logging
from typing import List, Set, Tuple

logger = logging.getLogger("nova.sandbox.policy")


class SecurityPolicyViolation(Exception):
    """Raised when generated code violates sandbox static security policies."""
    def __init__(self, message: str, rule: str = "SECURITY_VIOLATION"):
        super().__init__(message)
        self.message = message
        self.rule = rule


# Forbidden modules that could bypass process/network isolation
DISALLOWED_MODULES: Set[str] = {
    "subprocess",
    "os.system",
    "pty",
    "shutil",
    "socket",
    "urllib",
    "urllib.request",
    "requests",
    "http.client",
    "ftplib",
    "telnetlib",
    "asyncio.subprocess",
    "ctypes",
    "posix",
    "_winapi",
    "msvcrt",
}

# Forbidden builtin functions
DISALLOWED_BUILTINS: Set[str] = {
    "eval",
    "exec",
    "__import__",
    "compile",
    "globals",
    "locals",
}


class CodeSecurityPolicy:
    """Static AST security policy inspector for AI-generated Python code."""

    @classmethod
    def validate_code(cls, code: str) -> Tuple[bool, List[str]]:
        """Validate Python code against safety rules.
        
        Returns:
            (is_safe, list_of_violations)
        """
        if not code or not code.strip():
            return True, []

        violations: List[str] = []

        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return False, [f"Syntax error in code: {str(e)}"]

        for node in ast.walk(tree):
            # 1. Inspect import statements
            if isinstance(node, ast.Import):
                for alias in node.names:
                    mod_name = alias.name.lower()
                    if cls._is_module_disallowed(mod_name):
                        violations.append(f"Importing module '{alias.name}' is blocked by sandbox security policy.")

            # 2. Inspect from ... import ... statements
            elif isinstance(node, ast.ImportFrom):
                mod_name = (node.module or "").lower()
                if cls._is_module_disallowed(mod_name):
                    violations.append(f"Importing from '{node.module}' is blocked by sandbox security policy.")

            # 3. Inspect function calls (builtins and os.system)
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    func_name = node.func.id
                    if func_name in DISALLOWED_BUILTINS:
                        violations.append(f"Calling built-in function '{func_name}' is blocked by security policy.")
                elif isinstance(node.func, ast.Attribute):
                    attr_name = node.func.attr
                    # Check os.system, os.popen, os.kill, os.remove outside sandbox, etc.
                    if attr_name in ("system", "popen", "spawn", "kill", "execv", "execve"):
                        violations.append(f"Calling system execution function '{attr_name}' is blocked.")

        return len(violations) == 0, violations

    @classmethod
    def _is_module_disallowed(cls, module_name: str) -> bool:
        if module_name in DISALLOWED_MODULES:
            return True
        for disallowed in DISALLOWED_MODULES:
            if module_name.startswith(disallowed + "."):
                return True
        return False
