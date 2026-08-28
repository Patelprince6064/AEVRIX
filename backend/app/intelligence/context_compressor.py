"""Context compression and deduplication."""
import re
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class CompressionResult:
    original_tokens: int
    compressed_tokens: int
    compression_ratio: float
    content: str
    preserved_sections: List[str]


class ContextCompressor:
    """Compresses context to fit within token budgets while preserving critical information."""

    NEVER_COMPRESS_CATEGORIES = {
        "security_constraints",
        "approval_requirements",
        "current_user_request",
        "explicit_user_instructions",
    }

    def __init__(self, target_ratio: float = 0.6):
        self.target_ratio = target_ratio

    def estimate_tokens(self, text: str) -> int:
        return max(1, len(text) // 4)

    def compress(
        self,
        sections: List[Dict[str, str]],
        max_tokens: int,
    ) -> CompressionResult:
        total_original = 0
        protected_sections: List[str] = []
        compressible_sections: List[str] = []

        for section in sections:
            content = section.get("content", "")
            category = section.get("category", "")
            tokens = self.estimate_tokens(content)
            total_original += tokens

            if category in self.NEVER_COMPRESS_CATEGORIES:
                protected_sections.append(content)
            else:
                compressible_sections.append(content)

        protected_tokens = sum(self.estimate_tokens(s) for s in protected_sections)
        available_for_compressible = max(0, max_tokens - protected_tokens)

        compressed_parts = []
        current_tokens = 0

        for section_text in compressible_sections:
            section_tokens = self.estimate_tokens(section_text)
            if current_tokens + section_tokens <= available_for_compressible:
                compressed_parts.append(section_text)
                current_tokens += section_tokens
            else:
                remaining = available_for_compressible - current_tokens
                if remaining > 100:
                    truncated = self._smart_truncate(section_text, remaining)
                    compressed_parts.append(truncated)
                    current_tokens += self.estimate_tokens(truncated)
                break

        all_sections = protected_sections + compressed_parts
        combined = "\n\n".join(all_sections)
        compressed_tokens = self.estimate_tokens(combined)

        return CompressionResult(
            original_tokens=total_original,
            compressed_tokens=compressed_tokens,
            compression_ratio=compressed_tokens / total_original if total_original > 0 else 1.0,
            content=combined,
            preserved_sections=protected_sections,
        )

    def _smart_truncate(self, text: str, max_tokens: int) -> str:
        max_chars = max_tokens * 4
        if len(text) <= max_chars:
            return text

        truncated = text[:max_chars]

        for sep in ["\n\n", "\n", ". ", ", ", " "]:
            last_idx = truncated.rfind(sep)
            if last_idx > max_chars * 0.5:
                return truncated[: last_idx + len(sep)].rstrip()

        return truncated.rstrip() + "..."

    def remove_duplicates(self, texts: List[str], threshold: float = 0.8) -> List[str]:
        if not texts:
            return []

        unique: List[str] = [texts[0]]
        for text in texts[1:]:
            is_dup = False
            for existing in unique:
                if self._overlap_ratio(text, existing) > threshold:
                    is_dup = True
                    break
            if not is_dup:
                unique.append(text)
        return unique

    def _overlap_ratio(self, a: str, b: str) -> float:
        words_a = set(a.lower().split())
        words_b = set(b.lower().split())
        if not words_a or not words_b:
            return 0.0
        intersection = words_a & words_b
        union = words_a | words_b
        return len(intersection) / len(union) if union else 0.0

    def summarize_conversation(
        self,
        messages: List[Dict[str, str]],
        max_tokens: int = 500,
    ) -> str:
        if not messages:
            return ""

        total_tokens = sum(self.estimate_tokens(m.get("content", "")) for m in messages)
        if total_tokens <= max_tokens:
            return "\n".join(f"{m.get('role', 'unknown')}: {m.get('content', '')}" for m in messages)

        important_messages = []
        recent_count = min(3, len(messages))
        important_messages.extend(messages[-recent_count:])

        summary_parts = []
        for msg in messages[:-recent_count]:
            content = msg.get("content", "")
            if any(kw in content.lower() for kw in ["important", "remember", "must", "critical", "decision"]):
                summary_parts.append(content[:200])

        result_parts = []
        if summary_parts:
            result_parts.append("Previous discussion summary:")
            result_parts.extend(summary_parts)

        for msg in important_messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            truncated = self._smart_truncate(content, max_tokens // (recent_count + 1))
            result_parts.append(f"{role}: {truncated}")

        return "\n".join(result_parts)
