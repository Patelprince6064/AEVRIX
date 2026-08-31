"""Repository handling CRUD operations for tool execution records."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import ToolExecution


class ToolExecutionRepository:
    """Repository handling persistence and queries for tool executions."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        conversation_id: str,
        tool_name: str,
        arguments: Dict[str, Any] | str,
        status: str = "completed",
        result: Optional[Any] = None,
        error: Optional[str] = None,
        message_id: Optional[str] = None,
        started_at: Optional[datetime] = None,
        completed_at: Optional[datetime] = None,
        duration_ms: float = 0.0,
    ) -> ToolExecution:
        # Sanitize arguments string
        args_str = json.dumps(arguments) if isinstance(arguments, dict) else str(arguments)

        # Sanitize result string
        result_str = (
            json.dumps(result) if isinstance(result, (dict, list))
            else (str(result) if result is not None else None)
        )

        now = datetime.now(tz=timezone.utc)
        record = ToolExecution(
            conversation_id=conversation_id,
            tool_name=tool_name,
            arguments=args_str,
            status=status,
            result=result_str,
            error=error,
            message_id=message_id,
            started_at=started_at or now,
            completed_at=completed_at or now,
            duration_ms=duration_ms,
        )

        self.session.add(record)
        await self.session.flush()
        await self.session.refresh(record)
        return record

    async def list_by_conversation(self, conversation_id: str) -> List[ToolExecution]:
        query = (
            select(ToolExecution)
            .where(ToolExecution.conversation_id == conversation_id)
            .order_by(ToolExecution.started_at.asc())
        )
        result = await self.session.execute(query)
        return list(result.scalars().all())
