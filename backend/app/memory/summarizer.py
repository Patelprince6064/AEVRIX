"""Conversation summarizer for compressing long message histories into durable context."""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ConversationSummaryDB, Message as DBMessage


class ConversationSummarizer:
    """Summarizes extended conversations into compact semantic points."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_summary(self, conversation_id: str) -> Optional[str]:
        """Fetch current summary for a conversation."""
        stmt = select(ConversationSummaryDB).where(ConversationSummaryDB.conversation_id == conversation_id)
        result = await self.session.execute(stmt)
        record = result.scalar_one_or_none()
        return record.summary if record else None

    async def update_summary(self, conversation_id: str, summary_text: str, message_count: int) -> ConversationSummaryDB:
        """Upsert conversation summary."""
        stmt = select(ConversationSummaryDB).where(ConversationSummaryDB.conversation_id == conversation_id)
        result = await self.session.execute(stmt)
        record = result.scalar_one_or_none()

        if record:
            record.summary = summary_text
            record.message_count = message_count
        else:
            record = ConversationSummaryDB(
                conversation_id=conversation_id,
                summary=summary_text,
                message_count=message_count,
            )
            self.session.add(record)

        await self.session.flush()
        return record

    @staticmethod
    def create_heuristic_summary(messages: List[DBMessage]) -> str:
        """Generate a structured summary from message history without LLM token cost."""
        if not messages:
            return ""

        topics = []
        for msg in messages:
            if msg.role == "user" and len(msg.content.strip()) > 15:
                # First sentence or 80 chars
                snippet = msg.content.strip().split("\n")[0][:80]
                topics.append(f"- User discussed: {snippet}")

        if not topics:
            return "Conversation history recorded."

        return "Summary of key topics:\n" + "\n".join(topics[:10])
