"""Permission management for computer use sessions."""
from typing import Dict, List, Optional, Set
from backend.app.computer_use.state import RiskLevel
from backend.app.core.logging import logger


class ComputerUsePermissions:
    """Manages permissions for computer-use actions."""

    def __init__(
        self,
        allowed_domains: Optional[List[str]] = None,
        blocked_domains: Optional[List[str]] = None,
        allowed_actions: Optional[List[str]] = None,
        denied_actions: Optional[List[str]] = None,
        requires_approval_for: Optional[List[str]] = None,
        dry_run: bool = False,
    ):
        self.allowed_domains: Set[str] = set(allowed_domains) if allowed_domains else set()
        self.blocked_domains: Set[str] = set(blocked_domains) if blocked_domains else set()
        self.allowed_actions: Set[str] = set(allowed_actions) if allowed_actions else set()
        self.denied_actions: Set[str] = set(denied_actions) if denied_actions else set()
        self.requires_approval_for: Set[str] = set(requires_approval_for) if requires_approval_for else set()
        self.dry_run = dry_run

    def is_domain_allowed(self, domain: str) -> bool:
        if self.blocked_domains and domain in self.blocked_domains:
            return False
        if self.allowed_domains:
            return domain in self.allowed_domains
        return True

    def is_action_allowed(self, action_type: str) -> bool:
        if self.denied_actions and action_type in self.denied_actions:
            return False
        if self.allowed_actions:
            return action_type in self.allowed_actions
        return True

    def requires_approval(self, action_type: str, risk_level: str) -> bool:
        if action_type in self.requires_approval_for:
            return True
        if risk_level in (RiskLevel.HIGH.value, RiskLevel.CRITICAL.value):
            return True
        return False

    def check_domain(self, url: str) -> bool:
        from urllib.parse import urlparse
        try:
            parsed = urlparse(url)
            domain = parsed.hostname or ""
            if domain.startswith("www."):
                domain = domain[4:]
            return self.is_domain_allowed(domain)
        except Exception:
            return False

    def to_dict(self) -> Dict:
        return {
            "allowed_domains": list(self.allowed_domains),
            "blocked_domains": list(self.blocked_domains),
            "allowed_actions": list(self.allowed_actions),
            "denied_actions": list(self.denied_actions),
            "requires_approval_for": list(self.requires_approval_for),
            "dry_run": self.dry_run,
        }
