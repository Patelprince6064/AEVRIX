"""Repository for MemorySettingsDB persistence."""
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import MemorySettingsDB


class MemorySettingsRepository:
    """Async repository for managing user memory configuration."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create(self, user_id: str) -> MemorySettingsDB:
        """Get user memory settings or initialize default record."""
        stmt = select(MemorySettingsDB).where(MemorySettingsDB.user_id == user_id)
        result = await self.session.execute(stmt)
        settings = result.scalar_one_or_none()

        if not settings:
            settings = MemorySettingsDB(
                user_id=user_id,
                enabled=True,
                min_importance=0.60,
                min_confidence=0.70,
                max_memories=8,
            )
            self.session.add(settings)
            await self.session.flush()
            await self.session.refresh(settings)

        return settings

    async def update_settings(self, user_id: str, **fields: Any) -> MemorySettingsDB:
        """Update memory settings for a user."""
        settings = await self.get_or_create(user_id)
        for k, v in fields.items():
            if hasattr(settings, k) and k != "user_id":
                setattr(settings, k, v)

        settings.updated_at = datetime.now(tz=timezone.utc)
        await self.session.flush()
        await self.session.refresh(settings)
        return settings
