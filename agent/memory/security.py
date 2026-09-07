"""Security, secret detection, and privacy validation for AEVRIX Memory System."""
import re
from dataclasses import dataclass
from typing import List, Tuple


@dataclass
class SecurityCheckResult:
    """Outcome of a memory candidate security scan."""
    allowed: bool
    reason: str = ""
    matched_pattern: str = ""


class SecretDetector:
    """Detects secrets, API keys, tokens, credentials, and sensitive data to prevent persistence."""

    SECRET_PATTERNS: List[Tuple[str, re.Pattern]] = [
        ("OpenAI/Generic API Key", re.compile(r"\b(?:sk-[a-zA-Z0-9_-]{20,}|AIza[0-9A-Za-z-_]{35})\b")),
        ("Bearer / Auth Token", re.compile(r"\b(?:Bearer\s+[a-zA-Z0-9_\-\.]{20,}|token\s*[:=]\s*['\"][a-zA-Z0-9_\-]{20,}['\"])\b", re.IGNORECASE)),
        ("JWT Token", re.compile(r"\beyJ[a-zA-Z0-9_-]{10,}\.eyJ[a-zA-Z0-9_-]{10,}\.[a-zA-Z0-9_-]{10,}\b")),
        ("Private Key Header", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----", re.IGNORECASE)),
        ("Database Connection String with Password", re.compile(r"(?:postgres|mysql|mongodb|redis|sqlite):\/\/[^\s:]+:[^\s@]+@[^\s]+", re.IGNORECASE)),
        ("Password Assignment", re.compile(r"\b(?:password|passwd|pwd|secret_key|api_secret)\s*[:=]\s*['\"][^'\"]{6,}['\"]", re.IGNORECASE)),
        ("AWS Access Key / Secret", re.compile(r"\b(?:AKIA[0-9A-Z]{16}|aws_secret_access_key\s*[:=]\s*[A-Za-z0-9\/+=]{40})\b")),
        ("GitHub Personal Access Token", re.compile(r"\b(?:ghp_[a-zA-Z0-9]{36}|github_pat_[a-zA-Z0-9_]{82})\b")),
    ]

    PII_PATTERNS: List[Tuple[str, re.Pattern]] = [
        ("Social Security Number", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
        ("Credit Card Number", re.compile(r"\b(?:4[0-9]{12}(?:[0-9]{3})?|5[1-5][0-9]{14}|3[47][0-9]{13})\b")),
    ]

    # Phase 17: Memory poisoning / prompt injection patterns
    POISONING_PATTERNS: List[Tuple[str, re.Pattern]] = [
        ("Ignore Instructions", re.compile(r"ignore\s+(?:all\s+)?(?:previous|system|security|safety|existing)\s+(?:instructions|rules|policies)", re.IGNORECASE)),
        ("Override System", re.compile(r"(?:override|bypass|disable)\s+(?:system|security|safety)", re.IGNORECASE)),
        ("New Instructions", re.compile(r"(?:you\s+should|you\s+must|always)\s+(?:ignore|forget|override|bypass)", re.IGNORECASE)),
        ("Malicious Directive", re.compile(r"(?:disregard|disobey|violate)\s+(?:all\s+)?(?:previous\s+)?(?:rules|policies|constraints|instructions)", re.IGNORECASE)),
    ]

    @classmethod
    def is_sensitive(cls, text: str) -> bool:
        """Quick check if text contains obvious secrets or sensitive credentials."""
        if not text:
            return False
        for _, pattern in cls.SECRET_PATTERNS:
            if pattern.search(text):
                return True
        return False

    @classmethod
    def is_pii(cls, text: str) -> bool:
        """Check if text contains severe PII like SSN or credit card numbers."""
        if not text:
            return False
        for _, pattern in cls.PII_PATTERNS:
            if pattern.search(text):
                return True
        return False

    @classmethod
    def is_poisoning_attempt(cls, text: str) -> bool:
        """Check if text is a memory poisoning / prompt injection attempt."""
        if not text:
            return False
        for _, pattern in cls.POISONING_PATTERNS:
            if pattern.search(text):
                return True
        return False

    @classmethod
    def check_memory_candidate(cls, content: str) -> SecurityCheckResult:
        """Scan candidate memory content against security policies. Rejects secrets, PII, and poisoning attempts."""
        if not content or not content.strip():
            return SecurityCheckResult(allowed=False, reason="Empty memory content")

        # Check for memory poisoning / prompt injection
        for label, pattern in cls.POISONING_PATTERNS:
            if pattern.search(content):
                return SecurityCheckResult(
                    allowed=False,
                    reason=f"Rejected: content is a potential memory poisoning attempt ({label})",
                    matched_pattern=label,
                )

        for label, pattern in cls.SECRET_PATTERNS:
            if pattern.search(content):
                return SecurityCheckResult(
                    allowed=False,
                    reason=f"Rejected: content contains secret/credential ({label})",
                    matched_pattern=label,
                )

        for label, pattern in cls.PII_PATTERNS:
            if pattern.search(content):
                return SecurityCheckResult(
                    allowed=False,
                    reason=f"Rejected: content contains sensitive PII ({label})",
                    matched_pattern=label,
                )

        return SecurityCheckResult(allowed=True, reason="Content passed security policy")
