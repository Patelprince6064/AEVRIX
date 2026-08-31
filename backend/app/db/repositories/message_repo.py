"""Message repository for database access."""
from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import Conversation, Message


class MessageRepository:
    """Repository handling CRUD operations for messages."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, conversation_id: str, role: str, content: str) -> Message:
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
        )
        self.session.add(message)

        # Update conversation updated_at timestamp
        query = select(Conversation).where(Conversation.id == conversation_id)
        result = await self.session.execute(query)
        conversation = result.scalar_one_or_none()
        if conversation:
            conversation.updated_at = datetime.now(tz=timezone.utc)

        await self.session.flush()
        await self.session.refresh(message)
        return message

    async def list_by_conversation(self, conversation_id: str) -> List[Message]:
        query = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
