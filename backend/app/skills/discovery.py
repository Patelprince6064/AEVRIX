"""Skill discovery and matching for AEVRIX Phase 16."""
import re
from typing import Dict, List, Optional, Tuple

from backend.app.skills.definition import SkillDefinition, SkillCategory, SkillStatus
from backend.app.core.logging import logger


# Keyword mappings for skill category detection
_CATEGORY_KEYWORDS: Dict[SkillCategory, List[str]] = {
    SkillCategory.RESEARCH: [
        "research", "investigate", "find information", "look up", "search for",
        "discover", "explore", "study", "analyze sources", "gather data",
        "latest developments", "news", "report", "survey", "literature review",
    ],
    SkillCategory.CODING: [
        "code", "program", "develop", "build", "implement", "software",
        "api", "function", "class", "debug", "fix code", "refactor",
        "test code", "unit test", "integration test", "deploy", "compile",
        "python", "javascript", "typescript", "rust", "golang", "java",
    ],
    SkillCategory.DOCUMENT: [
        "document", "pdf", "file", "upload", "read file", "analyze document",
        "extract text", "parse", "report", "spreadsheet", "word document",
        "presentation", "contract", "resume", "article",
    ],
    SkillCategory.DATA_ANALYSIS: [
        "data analysis", "analyze data", "csv", "xlsx", "spreadsheet",
        "statistics", "trend", "pattern", "correlation", "regression",
        "visualization", "chart", "graph", "dataset", "data science",
        "anomalies", "outliers", "distribution",
    ],
    SkillCategory.WRITING: [
        "write", "draft", "compose", "blog", "article", "essay",
        "content", "copy", "marketing", "email", "letter", "summary",
        "rewrite", "edit text", "proofread", "grammar",
    ],
    SkillCategory.VERIFICATION: [
        "verify", "validate", "check", "confirm", "audit", "review",
        "fact-check", "accuracy", "reliability", "credibility", "sources",
    ],
    SkillCategory.PRODUCTIVITY: [
        "organize", "plan", "schedule", "task", "project", "manage",
        "workflow", "automate", "productivity", "efficiency", "template",
    ],
}


class SkillDiscovery:
    """Discovers and matches skills based on user requests."""

    def __init__(self):
        self._keyword_cache: Dict[str, List[Tuple[SkillCategory, float]]] = {}

    def classify_intent(self, request: str) -> List[Tuple[SkillCategory, float]]:
        """Classify the user request into skill categories with confidence scores."""
        request_lower = request.lower()
        scores: Dict[SkillCategory, float] = {}

        for category, keywords in _CATEGORY_KEYWORDS.items():
            score = 0.0
            matched = 0
            for kw in keywords:
                if kw in request_lower:
                    # Longer keyword matches are worth more
                    weight = min(len(kw.split()) * 0.15, 0.5)
                    score += 0.2 + weight
                    matched += 1
            if matched > 0:
                # Diminishing returns for many matches
                scores[category] = min(score * (1.0 / (1.0 + matched * 0.1)), 1.0)

        if not scores:
            scores[SkillCategory.GENERAL] = 0.3

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        return ranked

    def find_matching_skills(
        self,
        request: str,
        available_skills: List[SkillDefinition],
        top_k: int = 5,
    ) -> List[Tuple[SkillDefinition, float]]:
        """Find skills matching a user request, ranked by relevance."""
        intent_scores = self.classify_intent(request)
        if not intent_scores:
            return []

        request_lower = request.lower()
        scored_skills: List[Tuple[SkillDefinition, float]] = []

        for skill in available_skills:
            if skill.status != SkillStatus.ACTIVE or not skill.enabled:
                continue

            score = 0.0

            # Category match (40% weight)
            for category, cat_score in intent_scores:
                if skill.category == category:
                    score += cat_score * 0.4
                    break

            # Description keyword match (30% weight)
            desc_lower = skill.description.lower()
            desc_words = set(re.findall(r'\w+', request_lower))
            desc_match_count = sum(1 for w in desc_words if w in desc_lower and len(w) > 2)
            if desc_words:
                desc_score = desc_match_count / max(len(desc_words), 1)
                score += desc_score * 0.3

            # Name match (15% weight)
            name_lower = skill.name.lower()
            name_words = set(re.findall(r'\w+', name_lower))
            name_match_count = sum(1 for w in desc_words if w in name_words and len(w) > 2)
            if name_words:
                name_score = name_match_count / max(len(name_words), 1)
                score += name_score * 0.15

            # Tool/agent capability match (15% weight)
            all_capable = set(skill.required_tools + skill.required_agents)
            if all_capable:
                cap_match = sum(1 for w in desc_words if any(w in c for c in all_capable))
                cap_score = cap_match / max(len(all_capable), 1)
                score += cap_score * 0.15

            if score > 0.05:  # Minimum threshold
                scored_skills.append((skill, round(score, 4)))

        scored_skills.sort(key=lambda x: x[1], reverse=True)
        return scored_skills[:top_k]

    def auto_select_skill(
        self,
        request: str,
        available_skills: List[SkillDefinition],
        confidence_threshold: float = 0.15,
    ) -> Optional[Tuple[SkillDefinition, float]]:
        """Automatically select the best skill if confidence is high enough."""
        matches = self.find_matching_skills(request, available_skills, top_k=1)
        if matches and matches[0][1] >= confidence_threshold:
            return matches[0]
        return None
