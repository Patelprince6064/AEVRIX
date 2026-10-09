"""Security controls for Crawl4AI web research.

Enforces:
- Strict HTTP/HTTPS scheme validation (rejects file://, javascript:, data:, etc.)
- DNS-resolution SSRF protection against RFC 1918, loopback, link-local, and cloud metadata (169.254.169.254)
- Domain allowlist checks when configured
- Revalidation of redirected destinations
- Detection of prohibited internal hosts
"""
import asyncio
import ipaddress
import re
import socket
from typing import List, Optional, Tuple
from urllib.parse import urlparse

from backend.app.browser.security import (
    ALLOWED_SCHEMES,
    DANGEROUS_SCHEMES,
    METADATA_HOSTS,
    PRIVATE_IP_RANGES,
    URLValidation,
    URLValidationResult,
)
from backend.app.core.logging import logger

_MAX_DNS_RESULTS = 16


class CrawlSecurity:
    """Security validation engine for web crawling."""

    def __init__(
        self,
        allowed_domains: Optional[List[str]] = None,
        blocked_domains: Optional[List[str]] = None,
        allow_private_ips: bool = False,
    ):
        self.allowed_domains = {d.strip().lower() for d in (allowed_domains or []) if d and d.strip()}
        self.blocked_domains = {d.strip().lower() for d in (blocked_domains or []) if d and d.strip()}
        self.allow_private_ips = allow_private_ips

    def is_ip_private(self, ip_str: str) -> bool:
        """Check if an IP address is private, loopback, link-local, or cloud metadata."""
        try:
            ip = ipaddress.ip_address(ip_str)
            if self.allow_private_ips:
                return False
            for net in PRIVATE_IP_RANGES:
                if ip in net:
                    return True
            return (
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_multicast
                or ip.is_reserved
                or ip.is_unspecified
            )
        except ValueError:
            return True

    def validate_url(self, url: str) -> URLValidation:
        """Validate URL scheme, structure, hostname, and static IP blocks."""
        if not url or not isinstance(url, str):
            return URLValidation(result=URLValidationResult.INVALID_URL, url=str(url), reason="Empty or invalid URL")

        url = url.strip()
        try:
            parsed = urlparse(url)
        except Exception:
            return URLValidation(result=URLValidationResult.INVALID_URL, url=url, reason="Failed to parse URL")

        scheme = (parsed.scheme or "").lower()
        if not scheme:
            return URLValidation(result=URLValidationResult.BLOCKED_PROTOCOL, url=url, reason="Missing URL scheme")
        if scheme in DANGEROUS_SCHEMES or scheme not in ALLOWED_SCHEMES:
            return URLValidation(
                result=URLValidationResult.BLOCKED_PROTOCOL,
                url=url,
                reason=f"Scheme '{scheme}' is prohibited. Only http and https are allowed.",
            )

        hostname = (parsed.hostname or "").lower()
        if not hostname:
            return URLValidation(result=URLValidationResult.INVALID_URL, url=url, reason="Missing hostname in URL")

        if hostname in METADATA_HOSTS:
            return URLValidation(result=URLValidationResult.BLOCKED_METADATA, url=url, reason=f"Access to cloud metadata '{hostname}' is blocked")

        if not self.allow_private_ips and (hostname == "localhost" or hostname.endswith(".localhost")):
            return URLValidation(result=URLValidationResult.BLOCKED_PRIVATE_IP, url=url, reason="Localhost access is prohibited")

        for blocked in self.blocked_domains:
            if hostname == blocked or hostname.endswith(f".{blocked}"):
                return URLValidation(result=URLValidationResult.BLOCKED_DOMAIN, url=url, reason=f"Domain '{hostname}' is blocked")

        if self.allowed_domains:
            matched = any(hostname == allowed or hostname.endswith(f".{allowed}") for allowed in self.allowed_domains)
            if not matched:
                return URLValidation(
                    result=URLValidationResult.BLOCKED_DOMAIN,
                    url=url,
                    reason=f"Domain '{hostname}' is not in the allowed domains list",
                )

        try:
            ipaddress.ip_address(hostname)
            if self.is_ip_private(hostname):
                return URLValidation(result=URLValidationResult.BLOCKED_PRIVATE_IP, url=url, reason=f"Direct access to private IP '{hostname}' is blocked")
        except ValueError:
            pass

        return URLValidation(result=URLValidationResult.VALID, url=url, reason="URL is valid")


    async def validate_destination_async(self, url: str) -> Tuple[bool, Optional[str]]:
        """Validate URL and resolve DNS to prevent DNS rebinding SSRF."""
        basic = self.validate_url(url)
        if not basic.is_valid:
            return False, basic.reason

        if self.allow_private_ips:
            return True, None

        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower()
        port = parsed.port or (443 if parsed.scheme == "https" else 80)

        try:
            ipaddress.ip_address(hostname)
            return True, None
        except ValueError:
            pass

        loop = asyncio.get_running_loop()
        try:
            addrinfo = await loop.run_in_executor(
                None,
                lambda: socket.getaddrinfo(hostname, port, proto=socket.IPPROTO_TCP),
            )
        except socket.gaierror as exc:
            return False, f"Failed to resolve hostname '{hostname}': {exc}"
        except Exception as exc:
            return False, f"DNS lookup failed for '{hostname}': {exc}"

        if not addrinfo:
            return False, f"Hostname '{hostname}' did not resolve to any addresses"

        checked = 0
        for entry in addrinfo[:_MAX_DNS_RESULTS]:
            sockaddr = entry[4]
            ip_str = sockaddr[0]
            checked += 1
            if self.is_ip_private(ip_str):
                logger.warning(
                    f"[CrawlSecurity] Hostname '{hostname}' resolved to prohibited address '{ip_str}'"
                )
                return False, f"Destination '{hostname}' resolves to prohibited address '{ip_str}'"

        return True, None
