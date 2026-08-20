"""Pydantic schemas for Conversations and Messages."""
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


class MessageSchema(BaseModel):
    """Schema for a message."""
    id: str
    conversation_id: str
    role: str = Field(..., description="Role of the message sender: 'user', 'assistant', or 'system'")
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationBase(BaseModel):
    title: str = Field("New Conversation", min_length=1, max_length=255)


class ConversationCreate(BaseModel):
    title: Optional[str] = Field(default="New Conversation", max_length=255)


class ConversationUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)


class ConversationResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationDetailResponse(ConversationResponse):
    messages: List[MessageSchema] = []

    model_config = ConfigDict(from_attributes=True)
