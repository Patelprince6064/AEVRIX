"""Skill definition dataclasses and enums for AEVRIX Phase 16."""
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid
import json


class SkillCategory(str, Enum):
    RESEARCH = "research"
    CODING = "coding"
    DOCUMENT = "document"
    DATA_ANALYSIS = "data_analysis"
    WRITING = "writing"
    VERIFICATION = "verification"
    BROWSER = "browser"
    PRODUCTIVITY = "productivity"
    GENERAL = "general"


class SkillStatus(str, Enum):
    ACTIVE = "active"
    DISABLED = "disabled"
    DRAFT = "draft"


class SkillOwner(str, Enum):
    SYSTEM = "system"
    USER = "user"


@dataclass
class SkillPermissions:
    allowed_tools: List[str] = field(default_factory=list)
    denied_tools: List[str] = field(default_factory=list)
    allowed_agents: List[str] = field(default_factory=list)
    denied_agents: List[str] = field(default_factory=list)
    max_model_calls: int = 50
    max_tool_calls: int = 30

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "SkillPermissions":
        if not d:
            return cls()
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class SkillDefinition:
    """Core skill definition used by the registry and executor."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: Optional[str] = None  # None = system skill
    name: str = ""
    slug: str = ""
    description: str = ""
    category: SkillCategory = SkillCategory.GENERAL
    version: str = "1.0.0"
    status: SkillStatus = SkillStatus.ACTIVE
    owner: SkillOwner = SkillOwner.SYSTEM
    configuration: Dict[str, Any] = field(default_factory=dict)
    required_tools: List[str] = field(default_factory=list)
    required_agents: List[str] = field(default_factory=list)
    workflow_id: Optional[str] = None
    permissions: SkillPermissions = field(default_factory=SkillPermissions)
    input_schema: Dict[str, Any] = field(default_factory=dict)
    output_schema: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    is_system: bool = False
    enabled: bool = True
    max_depth: int = 3
    max_retries: int = 3
    timeout_seconds: float = 300.0
    created_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(tz=timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["category"] = self.category.value
        d["status"] = self.status.value
        d["owner"] = self.owner.value
        d["permissions"] = self.permissions.to_dict()
        d["created_at"] = self.created_at.isoformat()
        d["updated_at"] = self.updated_at.isoformat()
        return d

    @classmethod
    def from_db_row(cls, row) -> "SkillDefinition":
        """Create SkillDefinition from a database model row."""
        perms = SkillPermissions.from_dict(json.loads(row.permissions) if row.permissions else {})
        return cls(
            id=row.id,
            user_id=row.user_id,
            name=row.name,
            slug=row.slug,
            description=row.description or "",
            category=SkillCategory(row.category) if row.category else SkillCategory.GENERAL,
            version=row.version or "1.0.0",
            status=SkillStatus(row.status) if row.status else SkillStatus.ACTIVE,
            owner=SkillOwner(row.owner) if row.owner else SkillOwner.SYSTEM,
            configuration=json.loads(row.configuration) if row.configuration else {},
            required_tools=json.loads(row.required_tools) if row.required_tools else [],
            required_agents=json.loads(row.required_agents) if row.required_agents else [],
            workflow_id=row.workflow_id,
            permissions=perms,
            input_schema=json.loads(row.input_schema) if row.input_schema else {},
            output_schema=json.loads(row.output_schema) if row.output_schema else {},
            metadata=json.loads(row.metadata_json) if row.metadata_json else {},
            is_system=row.is_system or False,
            enabled=row.enabled if row.enabled is not None else True,
            max_depth=row.max_depth or 3,
            max_retries=row.max_retries or 3,
            timeout_seconds=row.timeout_seconds or 300.0,
            created_at=row.created_at or datetime.now(tz=timezone.utc),
            updated_at=row.updated_at or datetime.now(tz=timezone.utc),
        )
