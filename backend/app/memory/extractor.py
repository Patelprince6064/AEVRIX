"""Heuristic-based memory candidate extractor from conversation turns."""
import re
from dataclasses import dataclass
from typing import List, Optional

from agent.memory.types import MemorySourceType, MemoryType


@dataclass
class MemoryCandidate:
    """A candidate piece of knowledge or preference extracted from text."""
    content: str
    memory_type: MemoryType
    source_type: MemorySourceType
    confidence: float = 0.8
    importance: float = 0.7


class MemoryExtractor:
    """Extracts candidate memory facts and preferences conservatively without LLM overhead."""

    # Explicit memory declaration regexes
    EXPLICIT_PATTERNS = [
        re.compile(r"(?:please\s+)?(?:remember\s+that|note\s+that|keep\s+in\s+mind\s+that|save\s+to\s+memory[:\s]+)(.+)", re.IGNORECASE),
        re.compile(r"^remember[:\s]+(.+)", re.IGNORECASE),
    ]

    # Preference patterns
    PREFERENCE_PATTERNS = [
        re.compile(r"(?:i\s+(?:prefer|always\s+use|like|want)\s+)(.+)", re.IGNORECASE),
        re.compile(r"(?:my\s+preference\s+is\s+)(.+)", re.IGNORECASE),
    ]

    # Project patterns
    PROJECT_PATTERNS = [
        re.compile(r"(?:(?:the\s+)?(?:project|app|backend|frontend|system|nova)\s+(?:uses|is\s+built\s+with|is\s+using)\s+)(.+)", re.IGNORECASE),
        re.compile(r"(?:we\s+(?:decided\s+to\s+use|are\s+using|chose)\s+)(.+)", re.IGNORECASE),
    ]

    # Trivial phrases to filter out
    TRIVIAL_PHRASES = {
        "hello", "hi", "hey", "thanks", "thank you", "ok", "okay", "yes", "no", "sure",
        "what's the weather", "help me", "how are you", "good morning", "good evening",
    }

    @classmethod
    def is_trivial(cls, text: str) -> bool:
        """Check if message is a trivial greeting/chat without durable information."""
        clean = text.strip().lower()
        if len(clean) < 5 or clean in cls.TRIVIAL_PHRASES:
            return True
        return False

    @classmethod
    def extract_candidates(cls, text: str) -> List[MemoryCandidate]:
        """Extract high-confidence memory candidates from user/agent text."""
        if not text or cls.is_trivial(text):
            return []

        candidates: List[MemoryCandidate] = []
        lines = [line.strip() for line in text.split("\n") if line.strip()]

        for line in lines:
            # 1. Check explicit triggers
            for pat in cls.EXPLICIT_PATTERNS:
                match = pat.search(line)
                if match:
                    extracted = match.group(1).strip()
                    if len(extracted) >= 5:
                        candidates.append(
                            MemoryCandidate(
                                content=extracted,
                                memory_type=MemoryType.SEMANTIC,
                                source_type=MemorySourceType.USER_EXPLICIT,
                                confidence=1.0,
                                importance=0.90,
                            )
                        )

            # 2. Check preference triggers
            for pat in cls.PREFERENCE_PATTERNS:
                match = pat.search(line)
                if match:
                    extracted = match.group(0).strip()
                    if len(extracted) >= 8:
                        candidates.append(
                            MemoryCandidate(
                                content=extracted,
                                memory_type=MemoryType.PREFERENCE,
                                source_type=MemorySourceType.CONVERSATION,
                                confidence=0.85,
                                importance=0.80,
                            )
                        )

            # 3. Check project triggers
            for pat in cls.PROJECT_PATTERNS:
                match = pat.search(line)
                if match:
                    extracted = match.group(0).strip()
                    if len(extracted) >= 10:
                        candidates.append(
                            MemoryCandidate(
                                content=extracted,
                                memory_type=MemoryType.PROJECT,
                                source_type=MemorySourceType.CONVERSATION,
                                confidence=0.85,
                                importance=0.80,
                            )
                        )

        return candidates
