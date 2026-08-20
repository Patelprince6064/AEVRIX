"""Conversation repository for database access."""
from typing import List, Optional
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.app.db.models import Conversation, Message


class ConversationRepository:
    """Repository handling CRUD operations for conversations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, title: str = "New Conversation") -> Conversation:
        conversation = Conversation(title=title)
        self.session.add(conversation)
        await self.session.flush()
        await self.session.refresh(conversation)
        return conversation

    async def get_by_id(self, conversation_id: str, load_messages: bool = True) -> Optional[Conversation]:
        query = select(Conversation).where(Conversation.id == conversation_id)
        if load_messages:
            query = query.options(selectinload(Conversation.messages))
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def list_all(self, limit: int = 100, offset: int = 0) -> List[Conversation]:
        query = (
            select(Conversation)
            .order_by(desc(Conversation.updated_at))
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def update_title(self, conversation_id: str, new_title: str) -> Optional[Conversation]:
        conversation = await self.get_by_id(conversation_id, load_messages=False)
        if conversation:
            conversation.title = new_title
            await self.session.flush()
            await self.session.refresh(conversation)
        return conversation

    async def delete(self, conversation_id: str) -> bool:
        conversation = await self.get_by_id(conversation_id, load_messages=False)
        if not conversation:
            return False
        await self.session.delete(conversation)
        await self.session.flush()
        return True
