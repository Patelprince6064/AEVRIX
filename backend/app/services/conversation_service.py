"""Conversation Service handling business logic for sessions."""
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.logging import logger
from backend.app.db.models import Conversation
from backend.app.db.repositories.conversation_repo import ConversationRepository
from backend.app.schemas.conversation import ConversationCreate, ConversationUpdate


class ConversationNotFoundError(Exception):
    """Raised when conversation cannot be found."""
    pass


class ConversationService:
    """Service managing conversations."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = ConversationRepository(session)

    async def create_conversation(self, data: ConversationCreate, user_id: Optional[str] = None) -> Conversation:
        title = data.title.strip() if data.title and data.title.strip() else "New Conversation"
        conversation = await self.repo.create(title=title, user_id=user_id)
        logger.info(f"Created conversation id={conversation.id}, title='{conversation.title}', user={user_id}")
        return conversation

    async def get_conversation(self, conversation_id: str, user_id: Optional[str] = None) -> Conversation:
        conversation = await self.repo.get_by_id(conversation_id, load_messages=True, user_id=user_id)
        if not conversation:
            logger.warning(f"Conversation not found id={conversation_id}, user={user_id}")
            raise ConversationNotFoundError(f"Conversation with id '{conversation_id}' not found.")
        return conversation

    async def list_conversations(self, limit: int = 100, offset: int = 0, user_id: Optional[str] = None) -> List[Conversation]:
        return await self.repo.list_all(limit=limit, offset=offset, user_id=user_id)

    async def update_conversation(self, conversation_id: str, data: ConversationUpdate, user_id: Optional[str] = None) -> Conversation:
        conversation = await self.repo.update_title(conversation_id, new_title=data.title.strip(), user_id=user_id)
        if not conversation:
            raise ConversationNotFoundError(f"Conversation with id '{conversation_id}' not found.")
        logger.info(f"Updated conversation id={conversation_id}, new_title='{conversation.title}'")
        return conversation

    async def delete_conversation(self, conversation_id: str, user_id: Optional[str] = None) -> None:
        deleted = await self.repo.delete(conversation_id, user_id=user_id)
        if not deleted:
            raise ConversationNotFoundError(f"Conversation with id '{conversation_id}' not found.")
        logger.info(f"Deleted conversation id={conversation_id}")
