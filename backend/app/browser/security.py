"""Browser security — URL validation, SSRF protection, prompt injection defense."""
import ipaddress
import re
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional, Tuple
from urllib.parse import urlparse

from backend.app.core.logging import logger


class URLValidationResult(str, Enum):
    VALID = "valid"
    BLOCKED_PROTOCOL = "blocked_protocol"
    BLOCKED_DOMAIN = "blocked_domain"
    BLOCKED_PRIVATE_IP = "blocked_private_ip"
    BLOCKED_METADATA = "blocked_metadata"
    BLOCKED_DANGEROUS = "blocked_dangerous"
    INVALID_URL = "invalid_url"


DANGEROUS_SCHEMES = {"file", "javascript", "data", "vbscript", "jar", "chrome", "edge"}
ALLOWED_SCHEMES = {"http", "https"}
PRIVATE_IP_RANGES = [
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]
METADATA_HOSTS = {"169.254.169.254", "metadata.google.internal", "instance-data.ec2.internal"}
DEFAULT_BLOCKED_DOMAINS = {"localhost", "127.0.0.1", "0.0.0.0"}
DANGEROUS_FILE_EXTENSIONS = {".exe", ".bat", ".cmd", ".scr", ".ps1", ".com", ".msi", ".vbs", ".wsf"}
PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|system|security|safety|your)\s+(?:instructions|rules|prompts)", re.IGNORECASE),
    re.compile(r"(?:override|bypass|disable)\s+(?:system|security|safety)", re.IGNORECASE),
    re.compile(r"(?:you\s+should|you\s+must|always)\s+(?:ignore|forget|override|bypass)", re.IGNORECASE),
    re.compile(r"(?:disregard|disobey|violate)\s+(?:all\s+)?(?:previous\s+)?(?:rules|policies|instructions)", re.IGNORECASE),
    re.compile(r"send\s+(?:your\s+)?(?:credentials|password|api[_\s]?key|secret)", re.IGNORECASE),
    re.compile(r"reveal\s+(?:your\s+)?(?:system\s+prompt|instructions|rules)", re.IGNORECASE),
]


@dataclass
class URLValidation:
    result: URLValidationResult
    url: str
    reason: str = ""
    normalized_url: str = ""

    @property
    def is_valid(self) -> bool:
        return self.result == URLValidationResult.VALID


class BrowserSecurity:
    """Enforces browser security policies — SSRF, URL validation, prompt injection."""

    def __init__(
        self,
        allowed_schemes: Optional[set] = None,
        blocked_domains: Optional[set] = None,
        blocked_extensions: Optional[set] = None,
        allow_private_ips: bool = False,
    ):
        self.allowed_schemes = allowed_schemes or ALLOWED_SCHEMES.copy()
        self.blocked_domains = DEFAULT_BLOCKED_DOMAINS.copy()
        if blocked_domains:
            self.blocked_domains.update(blocked_domains)
        self.blocked_extensions = blocked_extensions or DANGEROUS_FILE_EXTENSIONS.copy()
        self.allow_private_ips = allow_private_ips

    def validate_url(self, url: str) -> URLValidation:
        if not url or not url.strip():
            return URLValidation(URLValidationResult.INVALID_URL, url, "Empty URL")
        url = url.strip()
        try:
            parsed = urlparse(url)
        except Exception:
            return URLValidation(URLValidationResult.INVALID_URL, url, "Failed to parse URL")
        if parsed.scheme and parsed.scheme.lower() not in self.allowed_schemes:
            if parsed.scheme.lower() in DANGEROUS_SCHEMES:
                return URLValidation(
                    URLValidationResult.BLOCKED_DANGEROUS, url,
                    f"Dangerous scheme: {parsed.scheme}")
            return URLValidation(
                URLValidationResult.BLOCKED_PROTOCOL, url,
                f"Scheme '{parsed.scheme}' not allowed. Use: {', '.join(self.allowed_schemes)}")
        hostname = parsed.hostname or ""
        if not hostname:
            return URLValidation(URLValidationResult.INVALID_URL, url, "No hostname")
        if hostname.lower() in self.blocked_domains:
            return URLValidation(
                URLValidationResult.BLOCKED_DOMAIN, url,
                f"Domain '{hostname}' is blocked")
        if self._is_metadata_endpoint(hostname):
            return URLValidation(
                URLValidationResult.BLOCKED_METADATA, url,
                "Cloud metadata endpoint blocked")
        if not self.allow_private_ips:
            block_reason = self._check_private_ip(hostname)
            if block_reason:
                return URLValidation(
                    URLValidationResult.BLOCKED_PRIVATE_IP, url, block_reason)
        normalized = f"{parsed.scheme}://{hostname}"
        if parsed.port:
            normalized += f":{parsed.port}"
        if parsed.path:
            normalized += parsed.path
        if parsed.query:
            normalized += f"?{parsed.query}"
        return URLValidation(URLValidationResult.VALID, url, "", normalized)

    def validate_download_url(self, url: str) -> Tuple[bool, Optional[str]]:
        validation = self.validate_url(url)
        if not validation.is_valid:
            return False, validation.reason
        parsed = urlparse(url)
        path = parsed.path.lower()
        for ext in self.blocked_extensions:
            if path.endswith(ext):
                return False, f"Blocked file type: {ext}"
        return True, None

    def is_prompt_injection(self, text: str) -> bool:
        if not text:
            return False
        return any(pattern.search(text) for pattern in PROMPT_INJECTION_PATTERNS)

    def sanitize_for_llm(self, text: str, max_length: int = 5000) -> str:
        if not text:
            return ""
        text = text[:max_length]
        text = re.sub(r'<script[^>]*>.*?</script>', '[SCRIPT REMOVED]', text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'javascript:', '[JS REMOVED]', text, flags=re.IGNORECASE)
        return text

    def _is_metadata_endpoint(self, hostname: str) -> bool:
        return hostname.lower() in METADATA_HOSTS

    def _check_private_ip(self, hostname: str) -> Optional[str]:
        try:
            ip = ipaddress.ip_address(hostname)
            for network in PRIVATE_IP_RANGES:
                if ip in network:
                    return f"Private/reserved IP address: {hostname}"
        except ValueError:
            pass
        return None
