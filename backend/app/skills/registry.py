"""Central Skill Registry for AEVRIX Phase 16."""
import json
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.skills.definition import SkillDefinition, SkillCategory, SkillStatus, SkillOwner, SkillPermissions
from backend.app.skills.validator import SkillValidator, SkillValidationError
from backend.app.db.models import SkillDB
from backend.app.core.logging import logger


_registry: Optional["SkillRegistry"] = None


def get_skill_registry() -> "SkillRegistry":
    global _registry
    if _registry is None:
        _registry = SkillRegistry()
    return _registry


class SkillRegistry:
    """Central registry for managing skill definitions."""

    def __init__(self):
        self.validator = SkillValidator()
        self._cache: Dict[str, SkillDefinition] = {}

    async def register_skill(
        self, skill: SkillDefinition, db: AsyncSession, user_id: Optional[str] = None
    ) -> Tuple[bool, SkillDefinition, List[SkillValidationError]]:
        """Validate and register a skill. Returns (success, skill, errors)."""
        is_valid, errors = self.validator.validate(skill)
        if not is_valid:
            return False, skill, errors

        # Check slug uniqueness for this user
        existing = await self._get_by_slug(skill.slug, skill.user_id, db)
        if existing and existing.id != skill.id:
            errors.append(SkillValidationError("slug", "Slug already exists for this user", "DUPLICATE"))
            return False, skill, errors

        # Check if system skill name conflicts
        if skill.owner == SkillOwner.SYSTEM:
            existing_system = await self._get_by_slug(skill.slug, None, db)
            if existing_system and existing_system.id != skill.id:
                errors.append(SkillValidationError("slug", "System skill slug already exists", "DUPLICATE"))
                return False, skill, errors

        # Persist to database
        now = datetime.now(tz=timezone.utc)
        skill.updated_at = now

        db_model = await self._upsert_skill(skill, db)
        if db_model:
            skill.id = db_model.id
            self._cache[skill.id] = skill

        logger.info("Registered skill: %s (id=%s)", skill.slug, skill.id)
        return True, skill, []

    async def get_skill(self, skill_id: str, db: AsyncSession, user_id: Optional[str] = None) -> Optional[SkillDefinition]:
        """Retrieve a skill by ID with user isolation."""
        # Check cache first
        if skill_id in self._cache:
            cached = self._cache[skill_id]
            if cached.is_system or cached.user_id == user_id:
                return cached

        query = select(SkillDB).where(SkillDB.id == skill_id)
        result = await db.execute(query)
        row = result.scalar_one_or_none()
        if not row:
            return None

        # User isolation: system skills are visible to all, user skills only to owner
        if not row.is_system and row.user_id != user_id:
            return None

        skill = SkillDefinition.from_db_row(row)
        self._cache[skill.id] = skill
        return skill

    async def get_skill_by_slug(self, slug: str, db: AsyncSession, user_id: Optional[str] = None) -> Optional[SkillDefinition]:
        """Retrieve a skill by slug."""
        skill = await self._get_by_slug(slug, user_id, db)
        if skill and (skill.is_system or skill.user_id == user_id):
            return skill
        return None

    async def list_skills(
        self,
        db: AsyncSession,
        user_id: Optional[str] = None,
        category: Optional[str] = None,
        include_system: bool = True,
        include_disabled: bool = False,
    ) -> List[SkillDefinition]:
        """List skills accessible to a user."""
        conditions = []
        if not include_disabled:
            conditions.append(SkillDB.enabled == True)

        if category:
            conditions.append(SkillDB.category == category)

        # User isolation: system skills + user's own skills
        if user_id:
            if include_system:
                conditions.append(
                    (SkillDB.is_system == True) | (SkillDB.user_id == user_id)
                )
            else:
                conditions.append(SkillDB.user_id == user_id)
        else:
            conditions.append(SkillDB.is_system == True)

        query = select(SkillDB)
        if conditions:
            query = query.where(and_(*conditions))
        query = query.order_by(SkillDB.created_at.desc())

        result = await db.execute(query)
        rows = result.scalars().all()
        skills = []
        for row in rows:
            skill = SkillDefinition.from_db_row(row)
            self._cache[skill.id] = skill
            skills.append(skill)
        return skills

    async def update_skill(
        self, skill_id: str, updates: Dict, db: AsyncSession, user_id: Optional[str] = None
    ) -> Optional[SkillDefinition]:
        """Update a skill definition."""
        skill = await self.get_skill(skill_id, db, user_id)
        if not skill:
            return None

        if skill.is_system:
            logger.warning("Attempted to update system skill %s", skill_id)
            return None

        # Apply updates
        for key, value in updates.items():
            if key == "category" and isinstance(value, str):
                value = SkillCategory(value)
            elif key == "status" and isinstance(value, str):
                value = SkillStatus(value)
            elif key == "permissions" and isinstance(value, dict):
                value = SkillPermissions.from_dict(value)
            if hasattr(skill, key):
                setattr(skill, key, value)

        skill.updated_at = datetime.now(tz=timezone.utc)

        # Re-validate
        is_valid, errors = self.validator.validate(skill)
        if not is_valid:
            logger.warning("Skill update validation failed: %s", errors)
            return None

        await self._upsert_skill(skill, db)
        self._cache[skill.id] = skill
        return skill

    async def enable_skill(self, skill_id: str, db: AsyncSession, user_id: Optional[str] = None) -> bool:
        """Enable a skill."""
        skill = await self.get_skill(skill_id, db, user_id)
        if not skill or skill.is_system:
            return False
        skill.enabled = True
        skill.status = SkillStatus.ACTIVE
        skill.updated_at = datetime.now(tz=timezone.utc)
        await self._upsert_skill(skill, db)
        self._cache[skill.id] = skill
        return True

    async def disable_skill(self, skill_id: str, db: AsyncSession, user_id: Optional[str] = None) -> bool:
        """Disable a skill."""
        skill = await self.get_skill(skill_id, db, user_id)
        if not skill or skill.is_system:
            return False
        skill.enabled = False
        skill.status = SkillStatus.DISABLED
        skill.updated_at = datetime.now(tz=timezone.utc)
        await self._upsert_skill(skill, db)
        self._cache[skill.id] = skill
        return True

    async def delete_skill(self, skill_id: str, db: AsyncSession, user_id: Optional[str] = None) -> bool:
        """Delete a user skill. System skills cannot be deleted."""
        skill = await self.get_skill(skill_id, db, user_id)
        if not skill:
            return False
        if skill.is_system:
            logger.warning("Attempted to delete system skill %s", skill_id)
            return False

        # Delete the database record directly
        result = await db.execute(select(SkillDB).where(SkillDB.id == skill_id))
        db_model = result.scalar_one_or_none()
        if db_model:
            await db.delete(db_model)
            self._cache.pop(skill_id, None)
            return True
        return False

    async def check_dependencies(
        self, skill: SkillDefinition, db: AsyncSession
    ) -> Tuple[bool, List[str]]:
        """Check if all skill dependencies are available."""
        missing = []

        # Check required agents
        from backend.app.agents.registry import AgentRegistry
        agent_registry = AgentRegistry()
        for agent_id in skill.required_agents:
            if not agent_registry.has_agent(agent_id):
                missing.append(f"agent:{agent_id}")

        # Check required tools
        from agent.tools.registry import ToolRegistry
        tool_registry = ToolRegistry()
        for tool_name in skill.required_tools:
            if not tool_registry.exists(tool_name):
                missing.append(f"tool:{tool_name}")

        return len(missing) == 0, missing

    async def check_permissions(
        self, skill: SkillDefinition, tool_name: str = None, agent_id: str = None
    ) -> bool:
        """Check if a skill has permission to use a tool or agent."""
        perms = skill.permissions
        if tool_name:
            if perms.denied_tools and tool_name in perms.denied_tools:
                return False
            if perms.allowed_tools and tool_name not in perms.allowed_tools:
                return False
        if agent_id:
            if perms.denied_agents and agent_id in perms.denied_agents:
                return False
            if perms.allowed_agents and agent_id not in perms.allowed_agents:
                return False
        return True

    # Private helpers

    async def _get_by_slug(self, slug: str, user_id: Optional[str], db: AsyncSession) -> Optional[SkillDefinition]:
        query = select(SkillDB).where(SkillDB.slug == slug)
        if user_id:
            query = query.where(
                (SkillDB.user_id == user_id) | (SkillDB.is_system == True)
            )
        else:
            query = query.where(SkillDB.is_system == True)
        result = await db.execute(query)
        row = result.scalar_one_or_none()
        if row:
            return SkillDefinition.from_db_row(row)
        return None

    async def _upsert_skill(self, skill: SkillDefinition, db: AsyncSession) -> Optional[SkillDB]:
        """Insert or update a skill in the database."""
        result = await db.execute(select(SkillDB).where(SkillDB.id == skill.id))
        existing = result.scalar_one_or_none()

        if existing:
            existing.name = skill.name
            existing.slug = skill.slug
            existing.description = skill.description
            existing.category = skill.category.value
            existing.version = skill.version
            existing.status = skill.status.value
            existing.owner = skill.owner.value
            existing.configuration = json.dumps(skill.configuration)
            existing.required_tools = json.dumps(skill.required_tools)
            existing.required_agents = json.dumps(skill.required_agents)
            existing.workflow_id = skill.workflow_id
            existing.permissions = json.dumps(skill.permissions.to_dict())
            existing.input_schema = json.dumps(skill.input_schema)
            existing.output_schema = json.dumps(skill.output_schema)
            existing.metadata_json = json.dumps(skill.metadata)
            existing.is_system = skill.is_system
            existing.enabled = skill.enabled
            existing.max_depth = skill.max_depth
            existing.max_retries = skill.max_retries
            existing.timeout_seconds = skill.timeout_seconds
            existing.updated_at = skill.updated_at
            await db.flush()
            return existing
        else:
            db_model = SkillDB(
                id=skill.id,
                user_id=skill.user_id,
                name=skill.name,
                slug=skill.slug,
                description=skill.description,
                category=skill.category.value,
                version=skill.version,
                status=skill.status.value,
                owner=skill.owner.value,
                configuration=json.dumps(skill.configuration),
                required_tools=json.dumps(skill.required_tools),
                required_agents=json.dumps(skill.required_agents),
                workflow_id=skill.workflow_id,
                permissions=json.dumps(skill.permissions.to_dict()),
                input_schema=json.dumps(skill.input_schema),
                output_schema=json.dumps(skill.output_schema),
                metadata_json=json.dumps(skill.metadata),
                is_system=skill.is_system,
                enabled=skill.enabled,
                max_depth=skill.max_depth,
                max_retries=skill.max_retries,
                timeout_seconds=skill.timeout_seconds,
                created_at=skill.created_at,
                updated_at=skill.updated_at,
            )
            db.add(db_model)
            await db.flush()
            return db_model
