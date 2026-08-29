"""Pydantic schemas for Chat interactions."""
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field

from backend.app.schemas.conversation import MessageSchema


class ChatMessageCreate(BaseModel):
    """Schema for sending a chat message to AEVRIX."""
    conversation_id: str = Field(..., description="ID of the conversation session")
    message: str = Field(..., min_length=1, description="Message content from user")


class ChatMessageResponse(BaseModel):
    """Schema for individual message response."""
    id: str
    conversation_id: str
    role: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ChatResponse(BaseModel):
    """Non-streaming complete chat response schema."""
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse


class StreamChunk(BaseModel):
    """Server-Sent Event data chunk structure."""
    type: str = Field(..., description="'chunk', 'done', or 'error'")
    content: Optional[str] = None
    message_id: Optional[str] = None
    conversation_id: Optional[str] = None
    error: Optional[str] = None
