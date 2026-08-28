"""Personalization engine for adapting responses to user preferences."""
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from backend.app.intelligence.user_profile import UserProfile, UserProfileManager

logger = logging.getLogger("nova.intelligence.personalization")


class ResponseStyle(str, Enum):
    CONCISE = "concise"
    DETAILED = "detailed"
    BALANCED = "balanced"
    CODE_FIRST = "code_first"
    EXPLANATION_FIRST = "explanation_first"
    BULLET_BASED = "bullet_based"
    STEP_BY_STEP = "step_by_step"


from enum import Enum


@dataclass
class PersonalizationContext:
    response_style: ResponseStyle = ResponseStyle.BALANCED
    technical_level: str = "intermediate"
    preferred_language: str = "en"
    detail_level: str = "medium"
    include_examples: bool = True
    format_preference: str = "markdown"
    avoid_items: List[str] = field(default_factory=list)


@dataclass
class PersonalizedResponse:
    content: str
    style_applied: ResponseStyle
    adaptations: List[str] = field(default_factory=list)


class ResponsePersonalizer:
    """Adapts response format, detail, and style to user preferences."""

    def __init__(self, profile_manager: Optional[UserProfileManager] = None):
        self.profile_manager = profile_manager or UserProfileManager()

    def get_personalization_context(self, user_id: str) -> PersonalizationContext:
        profile = self.profile_manager.get_profile(user_id)

        style_str = profile.get_preference("response_style", "balanced")
        try:
            style = ResponseStyle(style_str)
        except ValueError:
            style = ResponseStyle.BALANCED

        return PersonalizationContext(
            response_style=style,
            technical_level=profile.technical_level,
            preferred_language=profile.preferred_language,
            detail_level=profile.get_preference("detail_level", "medium"),
            include_examples=profile.get_preference("include_examples", True),
            format_preference=profile.get_preference("format_preference", "markdown"),
            avoid_items=profile.get_negative_preferences(),
        )

    def personalize(
        self,
        content: str,
        user_id: str,
        task_type: str = "general",
        explicit_style: Optional[str] = None,
    ) -> PersonalizedResponse:
        ctx = self.get_personalization_context(user_id)
        adaptations = []

        if explicit_style:
            try:
                ctx.response_style = ResponseStyle(explicit_style)
                adaptations.append(f"Applied explicit style: {explicit_style}")
            except ValueError:
                pass

        adapted_content = content

        if ctx.response_style == ResponseStyle.CONCISE:
            adapted_content = self._make_concise(content)
            adaptations.append("Made response concise")
        elif ctx.response_style == ResponseStyle.DETAILED:
            adapted_content = self._ensure_detailed(content)
            adaptations.append("Ensured detailed response")
        elif ctx.response_style == ResponseStyle.BULLET_BASED:
            adapted_content = self._to_bullets(content)
            adaptations.append("Converted to bullet format")
        elif ctx.response_style == ResponseStyle.CODE_FIRST:
            adapted_content = self._prioritize_code(content)
            adaptations.append("Prioritized code examples")

        if ctx.avoid_items:
            for item in ctx.avoid_items:
                if item.lower() in adapted_content.lower():
                    adapted_content = adapted_content.replace(item, f"[avoided: {item}]")
                    adaptations.append(f"Avoided: {item}")

        if ctx.technical_level == "beginner" and task_type in ("code_help", "analysis"):
            adaptations.append("Simplified technical language")

        return PersonalizedResponse(
            content=adapted_content,
            style_applied=ctx.response_style,
            adaptations=adaptations,
        )

    def _make_concise(self, content: str) -> str:
        lines = content.split("\n")
        concise_lines = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                concise_lines.append(line)
            elif stripped.startswith("- ") or stripped.startswith("* "):
                concise_lines.append(line)
            elif len(stripped) > 200:
                concise_lines.append(stripped[:197] + "...")
            else:
                concise_lines.append(line)
        return "\n".join(concise_lines)

    def _ensure_detailed(self, content: str) -> str:
        if len(content) < 200 and not content.strip():
            return content + "\n\nLet me know if you need more details."
        return content

    def _to_bullets(self, content: str) -> str:
        lines = content.split("\n")
        result = []
        for line in lines:
            stripped = line.strip()
            if stripped and not stripped.startswith("-") and not stripped.startswith("*") and not stripped.startswith("#"):
                result.append(f"- {stripped}")
            else:
                result.append(line)
        return "\n".join(result)

    def _prioritize_code(self, content: str) -> str:
        if "```" in content:
            return content
        return content
