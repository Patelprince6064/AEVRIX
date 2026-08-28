"""Conversation management API routes."""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.middleware import get_current_user
from backend.app.db.database import get_db
from backend.app.schemas.conversation import (
    ConversationCreate,
    ConversationDetailResponse,
    ConversationResponse,
    ConversationUpdate,
)
from backend.app.services.conversation_service import (
    ConversationNotFoundError,
    ConversationService,
)

router = APIRouter(prefix="/conversations", tags=["Conversations"])


def get_conversation_service(session: AsyncSession = Depends(get_db)) -> ConversationService:
    return ConversationService(session)


@router.post(
    "",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new conversation",
)
async def create_conversation(
    data: ConversationCreate = ConversationCreate(),
    current_user: dict = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
):
    """Create a new conversation session."""
    conversation = await service.create_conversation(data, user_id=current_user["user_id"])
    return conversation


@router.get(
    "",
    response_model=List[ConversationResponse],
    summary="List all conversations",
)
async def list_conversations(
    limit: int = 100,
    offset: int = 0,
    current_user: dict = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
):
    """Get recent conversations ordered by last update."""
    return await service.list_conversations(limit=limit, offset=offset, user_id=current_user["user_id"])


@router.get(
    "/{conversation_id}",
    response_model=ConversationDetailResponse,
    summary="Get conversation details and messages",
)
async def get_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
):
    """Get metadata and message history for a specific conversation."""
    try:
        return await service.get_conversation(conversation_id, user_id=current_user["user_id"])
    except ConversationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CONVERSATION_NOT_FOUND", "message": str(e)},
        )


@router.patch(
    "/{conversation_id}",
    response_model=ConversationResponse,
    summary="Rename conversation",
)
async def update_conversation(
    conversation_id: str,
    data: ConversationUpdate,
    current_user: dict = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
):
    """Update conversation title."""
    try:
        return await service.update_conversation(conversation_id, data, user_id=current_user["user_id"])
    except ConversationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CONVERSATION_NOT_FOUND", "message": str(e)},
        )


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete conversation",
)
async def delete_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user),
    service: ConversationService = Depends(get_conversation_service),
):
    """Delete a conversation and all its associated messages."""
    try:
        await service.delete_conversation(conversation_id, user_id=current_user["user_id"])
        return None
    except ConversationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CONVERSATION_NOT_FOUND", "message": str(e)},
        )
