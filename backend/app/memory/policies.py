"""Memory management and compliance policies."""
from dataclasses import dataclass
from typing import Optional

from agent.memory.security import SecretDetector
from backend.app.db.models import MemorySettingsDB
from backend.app.memory.extractor import MemoryCandidate


@dataclass
class PolicyEvaluationResult:
    """Result of evaluating a memory candidate against policies."""
    allowed: bool
    reason: str = ""
    sanitized_content: str = ""


class MemoryPolicy:
    """Evaluates candidates against sensitivity, security, length, and user preference policies."""

    MAX_CONTENT_CHARS = 2000

    @classmethod
    def evaluate(
        cls,
        candidate: MemoryCandidate,
        settings: Optional[MemorySettingsDB] = None,
    ) -> PolicyEvaluationResult:
        """Verify candidate meets all quality, size, security, and user configuration policies."""
        # 1. User Global Enable/Disable Check
        if settings and not settings.enabled:
            return PolicyEvaluationResult(allowed=False, reason="Memory persistence is disabled by user settings")

        # 2. Secret & PII Scan
        sec = SecretDetector.check_memory_candidate(candidate.content)
        if not sec.allowed:
            return PolicyEvaluationResult(allowed=False, reason=sec.reason)

        # 3. Size Limits
        content = candidate.content.strip()
        if len(content) < 5:
            return PolicyEvaluationResult(allowed=False, reason="Content too short to constitute durable memory")
        if len(content) > cls.MAX_CONTENT_CHARS:
            content = content[: cls.MAX_CONTENT_CHARS] + "..."

        # 4. Threshold Limits from User Settings
        if settings:
            if candidate.importance < settings.min_importance and candidate.source_type != "user_explicit":
                return PolicyEvaluationResult(
                    allowed=False,
                    reason=f"Importance ({candidate.importance:.2f}) below user threshold ({settings.min_importance:.2f})",
                )
            if candidate.confidence < settings.min_confidence and candidate.source_type != "user_explicit":
                return PolicyEvaluationResult(
                    allowed=False,
                    reason=f"Confidence ({candidate.confidence:.2f}) below user threshold ({settings.min_confidence:.2f})",
                )

        return PolicyEvaluationResult(
            allowed=True,
            reason="Approved by memory policy",
            sanitized_content=content,
        )
