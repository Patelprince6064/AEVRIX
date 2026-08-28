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

    async def create(self, title: str = "New Conversation", user_id: Optional[str] = None) -> Conversation:
        conversation = Conversation(title=title, user_id=user_id)
        self.session.add(conversation)
        await self.session.flush()
        await self.session.refresh(conversation)
        return conversation

    async def get_by_id(self, conversation_id: str, load_messages: bool = True, user_id: Optional[str] = None) -> Optional[Conversation]:
        query = select(Conversation).where(Conversation.id == conversation_id)
        if user_id:
            query = query.where(Conversation.user_id == user_id)
        if load_messages:
            query = query.options(selectinload(Conversation.messages))
        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def list_all(self, limit: int = 100, offset: int = 0, user_id: Optional[str] = None) -> List[Conversation]:
        query = select(Conversation)
        if user_id:
            query = query.where(Conversation.user_id == user_id)
        query = query.order_by(desc(Conversation.updated_at)).limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def update_title(self, conversation_id: str, new_title: str, user_id: Optional[str] = None) -> Optional[Conversation]:
        conversation = await self.get_by_id(conversation_id, load_messages=False, user_id=user_id)
        if conversation:
            conversation.title = new_title
            await self.session.flush()
            await self.session.refresh(conversation)
        return conversation

    async def delete(self, conversation_id: str, user_id: Optional[str] = None) -> bool:
        conversation = await self.get_by_id(conversation_id, load_messages=False, user_id=user_id)
        if not conversation:
            return False
        await self.session.delete(conversation)
        await self.session.flush()
        return True
