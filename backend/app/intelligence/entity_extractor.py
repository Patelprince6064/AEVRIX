"""Entity extraction from user messages."""
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ExtractedEntity:
    entity_type: str
    value: str
    confidence: float = 0.8
    start_pos: int = 0
    end_pos: int = 0


@dataclass
class EntityExtractionResult:
    entities: List[ExtractedEntity] = field(default_factory=list)
    project_references: List[str] = field(default_factory=list)
    file_references: List[str] = field(default_factory=list)
    technology_references: List[str] = field(default_factory=list)
    time_references: List[str] = field(default_factory=list)

    def has_entity(self, entity_type: str) -> bool:
        return any(e.entity_type == entity_type for e in self.entities)

    def get_entity_values(self, entity_type: str) -> List[str]:
        return [e.value for e in self.entities if e.entity_type == entity_type]


class EntityExtractor:
    """Extracts structured entities from user messages using heuristics."""

    FILE_PATTERN = re.compile(
        r'(?:file|document|read|open|write|edit|delete)\s+'
        r'[`"\']?([a-zA-Z0-9_\-./]+\.[a-zA-Z]{1,10})[`"\']?',
        re.IGNORECASE,
    )
    URL_PATTERN = re.compile(
        r'https?://[^\s<>\"\']+',
        re.IGNORECASE,
    )
    TECH_PATTERNS: List[tuple] = [
        (re.compile(r'\b(python|javascript|typescript|rust|go|java|c\+\+|ruby|php|swift|kotlin)\b', re.I), 'language'),
        (re.compile(r'\b(react|vue|angular|fastapi|django|flask|express|next\.js|svelte)\b', re.I), 'framework'),
        (re.compile(r'\b(postgres|mysql|mongodb|redis|sqlite|elasticsearch|cassandra)\b', re.I), 'database'),
        (re.compile(r'\b(docker|kubernetes|aws|azure|gcp|vercel|netlify)\b', re.I), 'platform'),
        (re.compile(r'\b(git|github|gitlab|jenkins|ci/cd|terraform|ansible)\b', re.I), 'devops'),
    ]
    TIME_PATTERNS = [
        re.compile(r'\b(today|yesterday|tomorrow|last\s+(?:week|month|year)|this\s+(?:week|month|year))\b', re.I),
        re.compile(r'\b(\d{1,2}[:/]\d{2}(?:\s*(?:am|pm))?)\b', re.I),
    ]
    PROJECT_PATTERN = re.compile(
        r'(?:project|repo|codebase|application|app|service)\s+'
        r'[`"\']?([a-zA-Z0-9_\-]+)[`"\']?',
        re.IGNORECASE,
    )
    PERSON_PATTERN = re.compile(
        r'(?:user|client|customer|admin|developer)\s+'
        r'[`"\']?([a-zA-Z0-9_\-]+)[`"\']?',
        re.IGNORECASE,
    )

    def extract(self, text: str) -> EntityExtractionResult:
        result = EntityExtractionResult()

        for m in self.FILE_PATTERN.finditer(text):
            result.entities.append(ExtractedEntity("file", m.group(1), 0.85))
            result.file_references.append(m.group(1))

        for m in self.URL_PATTERN.finditer(text):
            result.entities.append(ExtractedEntity("url", m.group(0), 0.95))

        for pattern, tech_type in self.TECH_PATTERNS:
            for m in pattern.finditer(text):
                result.entities.append(ExtractedEntity("technology", m.group(0).lower(), 0.9))
                result.technology_references.append(m.group(0).lower())

        for pattern in self.TIME_PATTERNS:
            for m in pattern.finditer(text):
                result.entities.append(ExtractedEntity("time", m.group(0).lower(), 0.85))
                result.time_references.append(m.group(0).lower())

        for m in self.PROJECT_PATTERN.finditer(text):
            result.entities.append(ExtractedEntity("project", m.group(1), 0.8))
            result.project_references.append(m.group(1))

        for m in self.PERSON_PATTERN.finditer(text):
            result.entities.append(ExtractedEntity("person", m.group(1), 0.7))

        code_indicators = ["```", "def ", "class ", "import ", "function ", "const ", "let ", "var "]
        for indicator in code_indicators:
            if indicator in text:
                result.entities.append(ExtractedEntity("code_block", indicator.strip(), 0.8))
                break

        return result
