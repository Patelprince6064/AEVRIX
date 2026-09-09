"""URL Security Validator for Phase 22.

Provides SSRF protection, URL validation, and safe navigation controls.
"""
import ipaddress
import logging
import re
import socket
from typing import Optional, Set, Tuple
from urllib.parse import urlparse

logger = logging.getLogger("nova.security.url")

DANGEROUS_SCHEMES = {"javascript", "data", "file", "ftp", "ssh", "telnet", "gopher"}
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
    ipaddress.ip_network("0.0.0.0/8"),
]

METADATA_HOSTS = {
    "169.254.169.254",
    "metadata.google.internal",
    "metadata.google.internal.",
    "instance-data.internal",
    "100.100.100.200",
    "fd00:ec2::254",
}

BLOCKED_DOMAINS = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "169.254.169.254",
    "0.0.0.0",
    "broadcasthost",
    "ip6-localhost",
    "ip6-loopback",
}

DANGEROUS_FILE_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".sh", ".bash", ".ps1", ".msi", ".com",
    ".scr", ".pif", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh",
    ".jar", ".class", ".py", ".pyc", ".rb", ".pl", ".cgi",
}


class URLSecurityValidator:
    """Validates URLs for SSRF protection and safe navigation."""

    def __init__(self):
        self._blocked_domains: Set[str] = set(BLOCKED_DOMAINS)
        self._allowed_domains: Set[str] = set()
        self._custom_blocked: Set[str] = set()

    def validate_url(self, url: str, check_dns: bool = False) -> Tuple[bool, str]:
        if not url or not isinstance(url, str):
            return False, "Empty or invalid URL"

        url = url.strip()

        try:
            parsed = urlparse(url)
        except Exception:
            return False, "Malformed URL"

        if parsed.scheme and parsed.scheme.lower() in DANGEROUS_SCHEMES:
            return False, f"Dangerous scheme: {parsed.scheme}"

        if parsed.scheme and parsed.scheme.lower() not in ALLOWED_SCHEMES:
            return False, f"Disallowed scheme: {parsed.scheme}"

        if not parsed.hostname:
            return False, "No hostname in URL"

        hostname = parsed.hostname.lower()

        if hostname in self._blocked_domains or hostname in self._custom_blocked:
            return False, f"Blocked domain: {hostname}"

        for blocked in self._blocked_domains:
            if hostname.endswith("." + blocked):
                return False, f"Blocked domain suffix: {hostname}"

        if hostname in METADATA_HOSTS:
            return False, "Cloud metadata endpoint blocked"

        if check_dns:
            try:
                addr_infos = socket.getaddrinfo(hostname, None)
                for family, _, _, _, sockaddr in addr_infos:
                    ip = ipaddress.ip_address(sockaddr[0])
                    if self._is_private_ip(ip):
                        return False, f"Private IP resolved: {ip}"
            except socket.gaierror:
                return False, f"DNS resolution failed for: {hostname}"

        return True, "URL validated"

    def validate_redirect(self, original_url: str, redirect_url: str) -> Tuple[bool, str]:
        valid, reason = self.validate_url(redirect_url)
        if not valid:
            return False, f"Redirect blocked: {reason}"

        original_parsed = urlparse(original_url)
        redirect_parsed = urlparse(redirect_url)

        if original_parsed.hostname != redirect_parsed.hostname:
            logger.warning(
                "Cross-domain redirect blocked: %s -> %s",
                original_parsed.hostname, redirect_parsed.hostname,
            )
            return False, "Cross-domain redirect not allowed"

        return True, "Redirect validated"

    def validate_download_url(self, url: str) -> Tuple[bool, str]:
        valid, reason = self.validate_url(url)
        if not valid:
            return False, reason

        parsed = urlparse(url)
        path = parsed.path.lower()

        for ext in DANGEROUS_FILE_EXTENSIONS:
            if path.endswith(ext):
                return False, f"Dangerous file extension: {ext}"

        return True, "Download URL validated"

    def sanitize_url(self, url: str) -> str:
        url = url.strip()

        url = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', url)

        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        return url

    def _is_private_ip(self, ip: ipaddress.IPAddress) -> bool:
        if ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified:
            return True

        for network in PRIVATE_IP_RANGES:
            if ip in network:
                return True

        return False

    def block_domain(self, domain: str) -> None:
        self._custom_blocked.add(domain.lower())

    def unblock_domain(self, domain: str) -> None:
        self._custom_blocked.discard(domain.lower())

    def allow_domain(self, domain: str) -> None:
        self._allowed_domains.add(domain.lower())

    def is_domain_allowed(self, domain: str) -> bool:
        if not self._allowed_domains:
            return True
        return domain.lower() in self._allowed_domains


_url_validator: Optional[URLSecurityValidator] = None


def get_url_validator() -> URLSecurityValidator:
    global _url_validator
    if _url_validator is None:
        _url_validator = URLSecurityValidator()
    return _url_validator
