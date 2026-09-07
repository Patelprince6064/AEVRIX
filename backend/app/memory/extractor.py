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

    EXPLICIT_PATTERNS = [
        re.compile(r"(?:please\s+)?(?:remember\s+that|note\s+that|keep\s+in\s+mind\s+that|save\s+to\s+memory[:\s]+)(.+)", re.IGNORECASE),
        re.compile(r"^remember[:\s]+(.+)", re.IGNORECASE),
    ]

    FORGET_PATTERNS = [
        re.compile(r"(?:forget|delete|remove)\s+(?:that\s+)?(.+)", re.IGNORECASE),
        re.compile(r"(?:don'?t\s+remember|stop\s+remembering)\s+(.+)", re.IGNORECASE),
    ]

    PREFERENCE_PATTERNS = [
        re.compile(r"(?:i\s+(?:prefer|always\s+use|like|want)\s+)(.+)", re.IGNORECASE),
        re.compile(r"(?:my\s+preference\s+is\s+)(.+)", re.IGNORECASE),
    ]

    PROJECT_PATTERNS = [
        re.compile(r"(?:(?:the\s+)?(?:project|app|backend|frontend|system|nova)\s+(?:uses|is\s+built\s+with|is\s+using)\s+)(.+)", re.IGNORECASE),
        re.compile(r"(?:we\s+(?:decided\s+to\s+use|are\s+using|chose)\s+)(.+)", re.IGNORECASE),
    ]

    PROCEDURAL_PATTERNS = [
        re.compile(r"(?:when\s+(?:creating|deploying|building|running)\s+.+,\s+)(?:always\s+|make\s+sure\s+to\s+)?(.+)", re.IGNORECASE),
        re.compile(r"(?:the\s+correct\s+(?:way|process|procedure)\s+to\s+.+?\s+is\s+)(.+)", re.IGNORECASE),
        re.compile(r"(?:before\s+(?:deploying|releasing|shipping)\s+.+?,\s+)(?:always\s+)?(.+)", re.IGNORECASE),
    ]

    CONVERSATIONAL_PATTERNS = [
        re.compile(r"(?:i\s+(?:just|recently|finished|completed)\s+)(.+)", re.IGNORECASE),
        re.compile(r"(?:currently\s+(?:working\s+on|debugging|investigating)\s+)(.+)", re.IGNORECASE),
    ]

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
    def is_forget_request(cls, text: str) -> bool:
        """Check if user is requesting to forget something."""
        for pat in cls.FORGET_PATTERNS:
            if pat.search(text):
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
            # 1. Explicit triggers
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

            # 2. Preference triggers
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

            # 3. Project triggers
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

            # 4. Procedural triggers
            for pat in cls.PROCEDURAL_PATTERNS:
                match = pat.search(line)
                if match:
                    extracted = match.group(0).strip()
                    if len(extracted) >= 10:
                        candidates.append(
                            MemoryCandidate(
                                content=extracted,
                                memory_type=MemoryType.PROCEDURAL,
                                source_type=MemorySourceType.CONVERSATION,
                                confidence=0.75,
                                importance=0.70,
                            )
                        )

            # 5. Conversational triggers (lower priority)
            for pat in cls.CONVERSATIONAL_PATTERNS:
                match = pat.search(line)
                if match:
                    extracted = match.group(0).strip()
                    if len(extracted) >= 8:
                        candidates.append(
                            MemoryCandidate(
                                content=extracted,
                                memory_type=MemoryType.CONVERSATIONAL,
                                source_type=MemorySourceType.CONVERSATION,
                                confidence=0.60,
                                importance=0.40,
                            )
                        )

        return candidates
