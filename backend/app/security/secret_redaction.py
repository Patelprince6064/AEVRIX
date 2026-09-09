"""Secret Redaction system for Phase 22.

Redacts sensitive values from logs, tool output, errors, and agent responses.
"""
import re
import logging
from typing import Any, Dict, List, Optional, Set

logger = logging.getLogger("nova.security.redaction")

# Patterns that indicate secrets
SECRET_PATTERNS = [
    (re.compile(r'sk-[a-zA-Z0-9]{20,}'), "sk-[REDACTED]"),
    (re.compile(r'nova_[a-zA-Z0-9]{20,}'), "nova_[REDACTED]"),
    (re.compile(r'ghp_[a-zA-Z0-9]{36}'), "ghp_[REDACTED]"),
    (re.compile(r'glpat-[a-zA-Z0-9\-]{20,}'), "glpat-[REDACTED]"),
    (re.compile(r'xox[bpsa]-[a-zA-Z0-9\-]{10,}'), "xox[REDACTED]-[REDACTED]"),
    (re.compile(r'AKIA[0-9A-Z]{16}'), "AKIA[REDACTED]"),
    (re.compile(r'eyJ[a-zA-Z0-9_-]{20,}\.[a-zA-Z0-9_-]{20,}\.[a-zA-Z0-9_-]{20,}'), "eyJ[REDACTED]"),
    (re.compile(r'(?i)bearer\s+[a-zA-Z0-9\-._~+/]+=*', re.IGNORECASE), "Bearer [REDACTED]"),
    (re.compile(r'(?i)authorization:\s*bearer\s+[^\s]+', re.IGNORECASE), "Authorization: Bearer [REDACTED]"),
    (re.compile(r'(?i)api[_-]?key[:\s=]+[a-zA-Z0-9\-._]{10,}', re.IGNORECASE), "api_key=[REDACTED]"),
    (re.compile(r'(?i)password[:\s=]+[^\s,;]{4,}', re.IGNORECASE), "password=[REDACTED]"),
    (re.compile(r'(?i)secret[:\s=]+[a-zA-Z0-9\-._]{10,}', re.IGNORECASE), "secret=[REDACTED]"),
    (re.compile(r'(?i)token[:\s=]+[a-zA-Z0-9\-._]{10,}', re.IGNORECASE), "token=[REDACTED]"),
    (re.compile(r'-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----'), "[PRIVATE_KEY_REDACTED]"),
    (re.compile(r'-----BEGIN CERTIFICATE-----'), "[CERTIFICATE_REDACTED]"),
    (re.compile(r'mysql://[^\s]+'), "mysql://[REDACTED]"),
    (re.compile(r'postgresql://[^\s]+'), "postgresql://[REDACTED]"),
    (re.compile(r'mongodb://[^\s]+'), "mongodb://[REDACTED]"),
    (re.compile(r'redis://[^\s]+'), "redis://[REDACTED]"),
]

# Environment variable names that contain secrets
SENSITIVE_ENV_VARS = {
    "JWT_SECRET", "SECRET_KEY", "LLM_API_KEY", "GOOGLE_CLIENT_SECRET",
    "DATABASE_URL", "SEARCH_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY",
    "GROQ_API_KEY", "AWS_SECRET_ACCESS_KEY", "AZURE_OPENAI_API_KEY",
    "REDIS_URL", "SMTP_PASSWORD", "STRIPE_SECRET_KEY", "PAYPAL_CLIENT_SECRET",
}


class SecretRedactor:
    """Redacts sensitive values from text and data structures."""

    def __init__(self):
        self._custom_patterns: List[tuple] = []
        self._allowed_secrets: Set[str] = set()

    def redact_text(self, text: str) -> str:
        if not text:
            return text

        result = text
        for pattern, replacement in SECRET_PATTERNS:
            result = pattern.sub(replacement, result)

        for pattern, replacement in self._custom_patterns:
            result = pattern.sub(replacement, result)

        return result

    def redact_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if not data:
            return data

        result = {}
        for key, value in data.items():
            if isinstance(value, str):
                result[key] = self.redact_text(value)
            elif isinstance(value, dict):
                result[key] = self.redact_dict(value)
            elif isinstance(value, list):
                result[key] = [
                    self.redact_dict(item) if isinstance(item, dict)
                    else self.redact_text(item) if isinstance(item, str)
                    else item
                    for item in value
                ]
            else:
                result[key] = value
        return result

    def redact_list(self, items: List[Any]) -> List[Any]:
        return [
            self.redact_dict(item) if isinstance(item, dict)
            else self.redact_text(item) if isinstance(item, str)
            else item
            for item in items
        ]

    def contains_secret(self, text: str) -> bool:
        if not text:
            return False

        for pattern, _ in SECRET_PATTERNS:
            if pattern.search(text):
                return True

        for pattern, _ in self._custom_patterns:
            if pattern.search(text):
                return True

        return False

    def add_pattern(self, pattern: str, replacement: str = "[REDACTED]") -> None:
        self._custom_patterns.append((re.compile(pattern), replacement))

    def redact_env_value(self, key: str, value: str) -> str:
        if key.upper() in SENSITIVE_ENV_VARS or key.upper().endswith("_SECRET") or key.upper().endswith("_KEY"):
            if value and len(value) > 4:
                return value[:2] + "*" * (len(value) - 4) + value[-2:]
        return value

    def safe_error_message(self, error: Exception) -> str:
        error_str = str(error)
        redacted = self.redact_text(error_str)

        safe_patterns = [
            (r'File "([^"]+)"', 'File "[PATH]"'),
            (r'line (\d+)', 'line [N]'),
            (r'localhost:\d+', 'localhost:[PORT]'),
            (r'127\.0\.0\.1:\d+', '127.0.0.1:[PORT]'),
        ]
        for pattern, replacement in safe_patterns:
            redacted = re.sub(pattern, replacement, redacted)

        return redacted[:500]


_redactor: Optional[SecretRedactor] = None


def get_secret_redactor() -> SecretRedactor:
    global _redactor
    if _redactor is None:
        _redactor = SecretRedactor()
    return _redactor
