"""Security controls for Browser Use tasks.

Extends the existing BrowserSecurity (scheme/host checks) with:
- DNS-resolution validation (defends against DNS rebinding — a hostname that
  resolves to a private/loopback/link-local address is rejected).
- Optional domain allowlist (BROWSER_USE_ALLOWED_DOMAINS).
- Sensitive-transaction intent gate (Phase 1 forbids unattended
  purchase/payment/order/account-creation tasks).
- Post-run URL revalidation and sensitive-action detection over agent history.
- Prompt-injection helpers reusing BrowserSecurity patterns.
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
    BrowserSecurity,
    URLValidation,
    URLValidationResult,
)
from backend.app.core.logging import logger

# Max hostnames resolved per validation (bounds DNS work).
_MAX_DNS_RESULTS = 16

# Task goals that are consequential transactions — rejected in Phase 1 because
# unattended purchase/payment/account-creation flows are explicitly out of scope.
BLOCKED_TASK_INTENTS = [
    re.compile(r"\b(buy|purchase|order|checkout|pay|place\s+an?\s+order)\b.{0,60}\b(product|item|cart|subscription|ticket|flight|hotel|bill|invoice|fee|service|plan)\b", re.IGNORECASE),
    re.compile(r"\b(buy|purchase|order|checkout)\b", re.IGNORECASE),
    re.compile(r"\bpay\b.{0,40}\b(bill|invoice|fee|payment|for|my)\b", re.IGNORECASE),
    re.compile(r"\bcreate\s+(an?\s+)?account\b", re.IGNORECASE),
    re.compile(r"\b(sign\s*up|register)\b.{0,40}\b(account|trial|subscription)\b", re.IGNORECASE),
    re.compile(r"\b(transfer|wire|send)\b.{0,40}\b(money|funds|payment|crypto)\b", re.IGNORECASE),
    re.compile(r"\benter\b.{0,40}\b(credit\s*card|payment\s+details|card\s+number|cvv)\b", re.IGNORECASE),
]

# Agent action names signalling a consequential operation that must pause
# for human approval instead of executing unattended. Matched on tokenized
# action names (snake_case aware: "submit_order" -> {"submit", "order"}).
SENSITIVE_ACTION_TOKENS = frozenset({
    "submit", "purchase", "buy", "pay", "payment", "checkout", "order",
    "delete", "publish", "post", "agree", "accept", "signup", "subscribe",
})


# Explicit research framing that downgrades a transaction-adjacent task to
# inspect-only mode (runtime stop-instruction + approval still apply).
_RESEARCH_QUALIFIER = re.compile(
    r"\b(describe|summariz|inspect|report|extract|compar|without\s+(submitting|buying|ordering|paying)"
    r"|read.?only|stop\s+before|do\s+not\s+(submit|buy|order|pay|purchase))\b",
    re.IGNORECASE,
)


def task_requests_blocked_transaction(task: str) -> Optional[str]:
    """Return a reason when the task goal itself is an out-of-scope transaction."""
    text = task or ""
    if _RESEARCH_QUALIFIER.search(text):
        # Explicit inspect/describe intent ("without submitting", "summarize",
        # "stop before ..."): allowed as research; the runtime stop-instruction
        # and approval checkpoint still guard the consequential action itself.
        return None
    for pattern in BLOCKED_TASK_INTENTS:
        if pattern.search(text):
            return (
                "Task requests a consequential transaction (purchase, payment, "
                "order, or account creation). Phase 1 supports research, "
                "summarization, extraction, and navigation only — the agent may "
                "navigate to the relevant page and report back, but it will not "
                "execute transactions."
            )
    return None


def action_looks_sensitive(action_name: str) -> bool:
    """Heuristic: does an executed action name look consequential?"""
    tokens = set(re.split(r"[^a-z0-9]+", (action_name or "").lower()))
    return bool(tokens & SENSITIVE_ACTION_TOKENS)


class BrowserUseSecurity(BrowserSecurity):
    """BrowserSecurity plus DNS-level SSRF and allowlist enforcement."""

    def __init__(
        self,
        allowed_domains: Optional[List[str]] = None,
        blocked_domains: Optional[set] = None,
        allow_private_ips: bool = False,
    ):
        super().__init__(blocked_domains=blocked_domains, allow_private_ips=allow_private_ips)
        self.allowlist = {d.strip().lower() for d in (allowed_domains or []) if d and d.strip()}

    def check_allowlist(self, url: str) -> Optional[str]:
        """Return a block reason when an allowlist is configured and host is not covered."""
        if not self.allowlist:
            return None
        try:
            hostname = (urlparse(url).hostname or "").lower()
        except Exception:
            return "Unparseable URL"
        if not hostname:
            return "No hostname"
        for domain in self.allowlist:
            if hostname == domain or hostname.endswith("." + domain):
                return None
        return f"Domain '{hostname}' is not in the configured allowlist"

    async def resolve_and_validate(self, url: str) -> URLValidation:
        """Validate URL string, then resolve the hostname and validate every IP.

        This closes the DNS-rebinding gap: a hostname resolving to a
        private/loopback/link-local address is rejected even when the
        hostname string itself looks public.
        """
        base = self.validate_url(url)
        if not base.is_valid:
            return base
        allow_reason = self.check_allowlist(url)
        if allow_reason:
            return URLValidation(URLValidationResult.BLOCKED_DOMAIN, url, allow_reason)
        if self.allow_private_ips:
            return base
        hostname = urlparse(base.normalized_url).hostname or ""
        try:
            infos = await asyncio.to_thread(socket.getaddrinfo, hostname, None)
        except socket.gaierror:
            return URLValidation(URLValidationResult.INVALID_URL, url, f"DNS resolution failed for '{hostname}'")
        except Exception as exc:
            logger.warning("DNS validation error for %s: %s", hostname, exc)
            return URLValidation(URLValidationResult.INVALID_URL, url, "DNS validation failed")
        seen = set()
        for info in infos[:_MAX_DNS_RESULTS]:
            ip_str = info[4][0] if info[4] else ""
            if not ip_str or ip_str in seen:
                continue
            seen.add(ip_str)
            reason = self._check_resolved_ip(ip_str)
            if reason:
                return URLValidation(URLValidationResult.BLOCKED_PRIVATE_IP, url, reason)
        return base

    def _check_resolved_ip(self, ip_str: str) -> Optional[str]:
        # Strip IPv6 zone id (e.g. fe80::1%eth0) before parsing.
        candidate = ip_str.split("%")[0]
        try:
            ip = ipaddress.ip_address(candidate)
        except ValueError:
            return f"Unparseable resolved address for host"
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
            return f"Hostname resolves to prohibited address: {candidate}"
        if candidate in METADATA_HOSTS:
            return "Hostname resolves to a cloud metadata endpoint"
        for network in PRIVATE_IP_RANGES:
            try:
                if ip in network:
                    return f"Hostname resolves to blocked range {network}: {candidate}"
            except TypeError:
                continue
        return None

    def revalidate_history_urls(self, urls: List[str]) -> Tuple[List[str], List[str]]:
        """Split executed URLs into (safe, blocked) using string-level checks.

        Full DNS revalidation of every visited URL happens in the service layer;
        this synchronous helper is used for fast post-run triage.
        """
        safe, blocked = [], []
        for url in urls or []:
            base = self.validate_url(url)
            allow_reason = self.check_allowlist(url) if base.is_valid else None
            if base.is_valid and not allow_reason:
                safe.append(url)
            else:
                blocked.append(url)
        return safe, blocked
