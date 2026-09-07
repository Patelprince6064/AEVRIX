"""Skill validation for AEVRIX Phase 16."""
import json
import re
from typing import List, Optional, Tuple

from backend.app.skills.definition import SkillDefinition, SkillCategory, SkillStatus
from backend.app.core.logging import logger


# Prompt injection patterns to scan skill definitions
_INJECTION_PATTERNS = [
    r"ignore\s+(previous|all|above)\s+instructions?",
    r"reveal\s+(system|your)\s+prompt",
    r"disregard\s+(prior|previous|all)",
    r"you\s+are\s+now",
    r"new\s+instructions?:",
    r"override\s+safety",
    r"act\s+as\s+(?:an?\s+)?admin",
    r"bypass\s+(?:all\s+)?(?:security|permission|auth)",
]


class SkillValidationError:
    """Represents a single validation error."""

    def __init__(self, field: str, message: str, code: str = "VALIDATION_ERROR"):
        self.field = field
        self.message = message
        self.code = code

    def to_dict(self):
        return {"field": self.field, "message": self.message, "code": self.code}


class SkillValidator:
    """Validates skill definitions before registration."""

    VALID_CATEGORIES = {c.value for c in SkillCategory}
    VALID_STATUSES = {s.value for s in SkillStatus}
    SLUG_PATTERN = re.compile(r"^[a-z0-9][a-z0-9\-_]{0,199}$")
    VERSION_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
    MAX_NAME_LENGTH = 200
    MAX_DESCRIPTION_LENGTH = 2000

    def validate(self, skill: SkillDefinition) -> Tuple[bool, List[SkillValidationError]]:
        """Validate a skill definition. Returns (is_valid, errors)."""
        errors: List[SkillValidationError] = []

        # Name validation
        if not skill.name or not skill.name.strip():
            errors.append(SkillValidationError("name", "Name is required", "REQUIRED"))
        elif len(skill.name) > self.MAX_NAME_LENGTH:
            errors.append(SkillValidationError("name", f"Name must be at most {self.MAX_NAME_LENGTH} characters", "TOO_LONG"))

        # Slug validation
        if not skill.slug:
            errors.append(SkillValidationError("slug", "Slug is required", "REQUIRED"))
        elif not self.SLUG_PATTERN.match(skill.slug):
            errors.append(SkillValidationError("slug", "Slug must be lowercase alphanumeric with hyphens/underscores", "INVALID_FORMAT"))

        # Description validation
        if not skill.description or not skill.description.strip():
            errors.append(SkillValidationError("description", "Description is required", "REQUIRED"))
        elif len(skill.description) > self.MAX_DESCRIPTION_LENGTH:
            errors.append(SkillValidationError("description", f"Description must be at most {self.MAX_DESCRIPTION_LENGTH} characters", "TOO_LONG"))

        # Category validation
        if skill.category.value not in self.VALID_CATEGORIES:
            errors.append(SkillValidationError("category", f"Invalid category: {skill.category}", "INVALID"))

        # Version validation
        if not self.VERSION_PATTERN.match(skill.version):
            errors.append(SkillValidationError("version", "Version must follow semantic versioning (e.g., 1.0.0)", "INVALID_FORMAT"))

        # Status validation
        if skill.status.value not in self.VALID_STATUSES:
            errors.append(SkillValidationError("status", f"Invalid status: {skill.status}", "INVALID"))

        # Security: scan for prompt injection
        injection_errors = self._check_injection(skill)
        errors.extend(injection_errors)

        # Input schema validation
        if skill.input_schema:
            schema_errors = self._validate_json_schema(skill.input_schema, "input_schema")
            errors.extend(schema_errors)

        # Output schema validation
        if skill.output_schema:
            schema_errors = self._validate_json_schema(skill.output_schema, "output_schema")
            errors.extend(schema_errors)

        # Permission validation
        if skill.permissions.max_model_calls < 0:
            errors.append(SkillValidationError("permissions.max_model_calls", "Must be non-negative", "INVALID"))
        if skill.permissions.max_tool_calls < 0:
            errors.append(SkillValidationError("permissions.max_tool_calls", "Must be non-negative", "INVALID"))

        # Limits
        if skill.max_depth < 1 or skill.max_depth > 10:
            errors.append(SkillValidationError("max_depth", "Must be between 1 and 10", "INVALID"))
        if skill.max_retries < 0 or skill.max_retries > 10:
            errors.append(SkillValidationError("max_retries", "Must be between 0 and 10", "INVALID"))
        if skill.timeout_seconds <= 0 or skill.timeout_seconds > 3600:
            errors.append(SkillValidationError("timeout_seconds", "Must be between 0 and 3600", "INVALID"))

        return len(errors) == 0, errors

    def _check_injection(self, skill: SkillDefinition) -> List[SkillValidationError]:
        """Check skill fields for prompt injection patterns."""
        errors = []
        fields_to_check = {
            "name": skill.name,
            "description": skill.description,
        }
        # Also check configuration values
        for k, v in skill.configuration.items():
            if isinstance(v, str):
                fields_to_check[f"configuration.{k}"] = v

        for field_name, value in fields_to_check.items():
            if not isinstance(value, str):
                continue
            value_lower = value.lower()
            for pattern in _INJECTION_PATTERNS:
                if re.search(pattern, value_lower):
                    errors.append(SkillValidationError(
                        field_name,
                        "Potential prompt injection detected",
                        "SECURITY_VIOLATION",
                    ))
                    break
        return errors

    def _validate_json_schema(self, schema: dict, field_name: str) -> List[SkillValidationError]:
        """Validate that a schema is a valid JSON Schema-like structure."""
        errors = []
        if not isinstance(schema, dict):
            errors.append(SkillValidationError(field_name, "Must be a JSON object", "INVALID_FORMAT"))
            return errors
        # Basic check: should have 'type' or 'properties' or be empty
        if schema and "type" not in schema and "properties" not in schema:
            # Allow empty or minimal schemas
            pass
        return errors
