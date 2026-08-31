"""User profile and preference management."""
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone

logger = logging.getLogger("nova.intelligence.user_profile")


class PreferenceSource(str, Enum):
    EXPLICIT = "explicit"
    INFERRED = "inferred"
    DEFAULT = "default"


@dataclass
class UserPreference:
    key: str
    value: Any
    source: PreferenceSource = PreferenceSource.DEFAULT
    confidence: float = 0.5
    created_at: str = ""
    updated_at: str = ""
    project_id: Optional[str] = None

    def __post_init__(self):
        now = datetime.now(tz=timezone.utc).isoformat()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now


@dataclass
class UserProfile:
    user_id: str
    preferences: Dict[str, UserPreference] = field(default_factory=dict)
    preferred_response_style: str = "balanced"
    preferred_language: str = "en"
    technical_level: str = "intermediate"
    preferred_frameworks: List[str] = field(default_factory=list)
    notification_preferences: Dict[str, bool] = field(default_factory=dict)
    workflow_preferences: Dict[str, Any] = field(default_factory=dict)
    tool_preferences: Dict[str, float] = field(default_factory=dict)
    negative_preferences: List[str] = field(default_factory=list)

    def get_preference(self, key: str, default: Any = None) -> Any:
        pref = self.preferences.get(key)
        return pref.value if pref else default

    def set_preference(
        self,
        key: str,
        value: Any,
        source: PreferenceSource = PreferenceSource.EXPLICIT,
        confidence: float = 1.0,
        project_id: Optional[str] = None,
    ) -> None:
        now = datetime.now(tz=timezone.utc).isoformat()
        existing = self.preferences.get(key)

        if existing and existing.source == PreferenceSource.EXPLICIT and source != PreferenceSource.EXPLICIT:
            logger.info(f"Skipping implicit update to explicit preference: {key}")
            return

        self.preferences[key] = UserPreference(
            key=key,
            value=value,
            source=source,
            confidence=confidence,
            created_at=existing.created_at if existing else now,
            updated_at=now,
            project_id=project_id or (existing.project_id if existing else None),
        )

    def get_negative_preferences(self) -> List[str]:
        return list(self.negative_preferences)

    def add_negative_preference(self, item: str) -> None:
        if item not in self.negative_preferences:
            self.negative_preferences.append(item)


class UserProfileManager:
    """Manages user profiles and preference learning."""

    def __init__(self):
        self._profiles: Dict[str, UserProfile] = {}

    def get_profile(self, user_id: str) -> UserProfile:
        if user_id not in self._profiles:
            self._profiles[user_id] = UserProfile(user_id=user_id)
        return self._profiles[user_id]

    def update_preference(
        self,
        user_id: str,
        key: str,
        value: Any,
        source: PreferenceSource = PreferenceSource.EXPLICIT,
        project_id: Optional[str] = None,
    ) -> UserProfile:
        profile = self.get_profile(user_id)
        profile.set_preference(key, value, source, project_id=project_id)
        logger.info(f"Updated preference for {user_id}: {key}={value} (source={source.value})")
        return profile

    def learn_from_feedback(
        self,
        user_id: str,
        feedback_type: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        profile = self.get_profile(user_id)

        if feedback_type == "positive":
            if context and "tool_name" in context:
                tool = context["tool_name"]
                current = profile.tool_preferences.get(tool, 0.5)
                profile.tool_preferences[tool] = min(1.0, current + 0.1)
                return f"Increased preference for tool: {tool}"

        elif feedback_type == "negative":
            if context and "tool_name" in context:
                tool = context["tool_name"]
                current = profile.tool_preferences.get(tool, 0.5)
                profile.tool_preferences[tool] = max(0.0, current - 0.15)
                return f"Decreased preference for tool: {tool}"

        elif feedback_type == "style_concise":
            profile.preferred_response_style = "concise"
            return "Updated response style to concise"

        elif feedback_type == "style_detailed":
            profile.preferred_response_style = "detailed"
            return "Updated response style to detailed"

        return None

    def detect_negative_preference(self, user_id: str, text: str) -> Optional[str]:
        lower = text.lower()
        avoid_patterns = [
            (r"(?:don't|do not|never)\s+(?:use|try)\s+(.+?)(?:\.|$)", "avoid"),
            (r"(?:stop|avoid)\s+(?:using\s+)?(.+?)(?:\.|$)", "avoid"),
            (r"(?:prefer|use)\s+(.+?)(?:\s+instead|$|\.|$)", "prefer"),
        ]

        import re
        for pattern, action in avoid_patterns:
            m = re.search(pattern, lower)
            if m:
                item = m.group(1).strip()
                profile = self.get_profile(user_id)
                if action == "avoid":
                    profile.add_negative_preference(item)
                    return f"Added negative preference: avoid {item}"
                elif action == "prefer":
                    profile.set_preference("preferred_approach", item, PreferenceSource.EXPLICIT)
                    return f"Added preference: prefer {item}"

        return None

    def format_preferences_for_context(self, user_id: str) -> str:
        profile = self.get_profile(user_id)
        lines = []

        if profile.preferred_response_style != "balanced":
            lines.append(f"Response style: {profile.preferred_response_style}")
        if profile.preferred_language != "en":
            lines.append(f"Language: {profile.preferred_language}")
        if profile.technical_level != "intermediate":
            lines.append(f"Technical level: {profile.technical_level}")
        if profile.preferred_frameworks:
            lines.append(f"Preferred frameworks: {', '.join(profile.preferred_frameworks)}")
        if profile.negative_preferences:
            lines.append(f"Avoid: {', '.join(profile.negative_preferences)}")

        for key, pref in profile.preferences.items():
            if pref.source == PreferenceSource.EXPLICIT:
                lines.append(f"User preference - {key}: {pref.value}")

        return "\n".join(lines) if lines else ""
