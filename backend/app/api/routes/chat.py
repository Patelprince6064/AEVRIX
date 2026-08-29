"""Chat API routes with streaming support."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from agent.models.base import LLMProviderError
from backend.app.auth.middleware import get_current_user
from backend.app.db.database import get_db
from backend.app.schemas.chat import (
    ChatMessageCreate,
    ChatMessageResponse,
    ChatResponse,
)
from backend.app.services.chat_service import ChatService
from backend.app.services.conversation_service import ConversationNotFoundError

router = APIRouter(prefix="/chat", tags=["Chat"])


def get_chat_service(session: AsyncSession = Depends(get_db)) -> ChatService:
    return ChatService(session)


@router.post(
    "",
    summary="Send chat message (supports both streaming and non-streaming)",
)
async def send_chat_message(
    data: ChatMessageCreate,
    stream: bool = Query(True, description="Enable SSE token streaming"),
    current_user: dict = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    """Send a message to AEVRIX and receive AI response.
    
    If stream=True (default), returns Server-Sent Events (text/event-stream).
    If stream=False, returns complete ChatResponse JSON.
    """
    if not data.message or not data.message.strip():
        raise HTTPException(
            status_code=422,
            detail={"code": "EMPTY_MESSAGE", "message": "Message content cannot be empty."},
        )

    # Add user_id to data for conversation ownership
    data_dict = data.model_dump()
    data_dict["user_id"] = current_user["user_id"]
    data = ChatMessageCreate(**data_dict)

    if stream:
        return StreamingResponse(
            service.stream_chat_response(data),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    try:
        user_msg, assistant_msg = await service.send_message_sync(data)
        return ChatResponse(
            user_message=ChatMessageResponse.model_validate(user_msg),
            assistant_message=ChatMessageResponse.model_validate(assistant_msg),
        )
    except ConversationNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CONVERSATION_NOT_FOUND", "message": str(e)},
        )
    except LLMProviderError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"code": e.code, "message": "Unable to generate response from AI provider."},
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"code": "INTERNAL_ERROR", "message": "An unexpected error occurred."},
        )


@router.post(
    "/stream",
    summary="Dedicated streaming chat endpoint (SSE)",
)
async def send_chat_message_stream(
    data: ChatMessageCreate,
    current_user: dict = Depends(get_current_user),
    service: ChatService = Depends(get_chat_service),
):
    """Explicit SSE streaming endpoint for chat."""
    if not data.message or not data.message.strip():
        raise HTTPException(
            status_code=422,
            detail={"code": "EMPTY_MESSAGE", "message": "Message content cannot be empty."},
        )

    # Add user_id to data for conversation ownership
    data_dict = data.model_dump()
    data_dict["user_id"] = current_user["user_id"]
    data = ChatMessageCreate(**data_dict)

    return StreamingResponse(
        service.stream_chat_response(data),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
