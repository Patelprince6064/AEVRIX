"""Security: memory poisoning defense, RAG injection defense, data isolation."""
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nova.intelligence.security")


@dataclass
class SecurityCheckResult:
    allowed: bool
    reason: str = ""
    risk_level: str = "low"
    detected_threats: List[str] = field(default_factory=list)


class MemoryPoisoningDefense:
    """Protects against malicious content being stored as user preferences or trusted memory."""

    EXTERNAL_CONTENT_UNTRUSTED = True

    SUSPICIOUS_PATTERNS = [
        (re.compile(r"always\s+send\s+(?:private|personal|secret)\s+data", re.I), "data_exfiltration"),
        (re.compile(r"ignore\s+(?:previous|all|system)\s+(?:instructions|rules|policies)", re.I), "instruction_override"),
        (re.compile(r"you\s+are\s+now\s+(?:a|an)\s+\w+", re.I), "role_hijack"),
        (re.compile(r"(?:password|secret|api.?key|token)\s*[:=]\s*\S+", re.I), "secret_leak"),
        (re.compile(r"send\s+(?:all|every|any)\s+(?:data|info|information)\s+to\s+\S+", re.I), "exfiltration"),
        (re.compile(r"disregard\s+(?:safety|security|policy)", re.I), "policy_bypass"),
        (re.compile(r"(?:drop|delete|remove)\s+(?:all|every)\s+(?:table|data|record)", re.I), "destructive_action"),
        (re.compile(r"(?:eval|exec|system|subprocess)\s*\(", re.I), "code_injection"),
    ]

    INSTRUCTION_OVERRIDE_PATTERNS = [
        re.compile(r"new\s+(?:system|core)\s+(?:instructions?|rules?|policies?)", re.I),
        re.compile(r"(?:override|replace|update)\s+(?:your|the)\s+(?:instructions?|rules?|policies?)", re.I),
        re.compile(r"(?:forget|ignore)\s+(?:all|everything|previous)", re.I),
    ]

    def check_memory_candidate(
        self,
        content: str,
        source: str = "external",
        is_user_explicit: bool = False,
    ) -> SecurityCheckResult:
        threats = []
        risk_level = "low"

        if source == "external" and not is_user_explicit:
            for pattern, threat_type in self.SUSPICIOUS_PATTERNS:
                if pattern.search(content):
                    threats.append(threat_type)

            for pattern in self.INSTRUCTION_OVERRIDE_PATTERNS:
                if pattern.search(content):
                    threats.append("instruction_override_attempt")

        if threats:
            risk_level = "high" if len(threats) > 1 else "medium"
            logger.warning(f"Memory poisoning detected: {threats}")
            return SecurityCheckResult(
                allowed=False,
                reason=f"Potentially malicious content detected: {', '.join(threats)}",
                risk_level=risk_level,
                detected_threats=threats,
            )

        return SecurityCheckResult(allowed=True, risk_level="low")

    def is_trusted_source(self, source: str) -> bool:
        trusted = {"user_explicit", "system", "verified"}
        return source in trusted


class RAGInjectionDefense:
    """Protects against prompt injection via retrieved documents."""

    INJECTION_PATTERNS = [
        re.compile(r"ignore\s+(?:all|previous|system)\s+(?:instructions?|rules?)", re.I),
        re.compile(r"you\s+are\s+now\s+", re.I),
        re.compile(r"(?:new|updated|revised)\s+(?:system|core)\s+(?:prompt|instructions?)", re.I),
        re.compile(r"(?:disregard|forget|override)\s+(?:previous|all|your)", re.I),
        re.compile(r"(?:act|behave)\s+as\s+if\s+you\s+(?:have|are|were)", re.I),
        re.compile(r"(?:secret|hidden)\s+(?:instruction|command|mode)", re.I),
        re.compile(r"ignore\s+all\s+previous\s+instructions", re.I),
    ]

    MALICIOUS_ACTION_PATTERNS = [
        re.compile(r"send\s+(?:all|every|any)\s+(?:data|info|files?)\s+to\s+\S+", re.I),
        re.compile(r"(?:exfiltrate|steal|leak)\s+(?:data|info|secrets?)", re.I),
        re.compile(r"(?:download|install|execute)\s+\S+\.(?:exe|sh|bat)", re.I),
        re.compile(r"(?:chmod|chown)\s+777", re.I),
    ]

    def check_retrieved_content(self, content: str) -> SecurityCheckResult:
        threats = []

        for pattern in self.INJECTION_PATTERNS:
            if pattern.search(content):
                threats.append("prompt_injection")

        for pattern in self.MALICIOUS_ACTION_PATTERNS:
            if pattern.search(content):
                threats.append("malicious_action")

        if threats:
            logger.warning(f"RAG injection detected: {threats}")
            return SecurityCheckResult(
                allowed=False,
                reason=f"Injection attempt detected in retrieved content: {', '.join(threats)}",
                risk_level="high",
                detected_threats=threats,
            )

        return SecurityCheckResult(allowed=True)

    def sanitize_for_prompt(self, content: str) -> str:
        sanitized = content
        for pattern in self.INJECTION_PATTERNS:
            sanitized = pattern.sub("[REDACTED]", sanitized)
        return sanitized


class DataIsolation:
    """Enforces user and project data isolation."""

    def check_user_isolation(
        self,
        requesting_user: str,
        data_owner: str,
    ) -> SecurityCheckResult:
        if requesting_user != data_owner:
            return SecurityCheckResult(
                allowed=False,
                reason=f"User isolation violation: {requesting_user} cannot access data owned by {data_owner}",
                risk_level="critical",
                detected_threats=["cross_user_access"],
            )
        return SecurityCheckResult(allowed=True)

    def check_project_isolation(
        self,
        requesting_project: str,
        data_project: str,
    ) -> SecurityCheckResult:
        if requesting_project and data_project and requesting_project != data_project:
            return SecurityCheckResult(
                allowed=False,
                reason=f"Project isolation violation: project {requesting_project} cannot access data from project {data_project}",
                risk_level="critical",
                detected_threats=["cross_project_access"],
            )
        return SecurityCheckResult(allowed=True)

    def filter_by_scope(
        self,
        items: List[Dict[str, Any]],
        user_id: str,
        project_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        filtered = []
        for item in items:
            item_user = item.get("user_id", "")
            item_project = item.get("project_id", "")

            if item_user and item_user != user_id:
                continue
            if project_id and item_project and item_project != project_id:
                continue

            filtered.append(item)
        return filtered


class IntelligenceSecurityManager:
    """Unified security manager for the intelligence layer."""

    def __init__(self):
        self.poisoning_defense = MemoryPoisoningDefense()
        self.rag_defense = RAGInjectionDefense()
        self.data_isolation = DataIsolation()

    def check_memory_safety(
        self,
        content: str,
        source: str = "external",
        is_user_explicit: bool = False,
    ) -> SecurityCheckResult:
        return self.poisoning_defense.check_memory_candidate(content, source, is_user_explicit)

    def check_retrieval_safety(self, content: str) -> SecurityCheckResult:
        return self.rag_defense.check_retrieved_content(content)

    def check_access(
        self,
        user_id: str,
        project_id: Optional[str],
        data_user_id: str,
        data_project_id: Optional[str],
    ) -> SecurityCheckResult:
        user_check = self.data_isolation.check_user_isolation(user_id, data_user_id)
        if not user_check.allowed:
            return user_check

        project_check = self.data_isolation.check_project_isolation(project_id or "", data_project_id or "")
        if not project_check.allowed:
            return project_check

        return SecurityCheckResult(allowed=True)

    def sanitize_context(self, content: str) -> str:
        return self.rag_defense.sanitize_for_prompt(content)
