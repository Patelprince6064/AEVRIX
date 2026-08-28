"""FastAPI route handlers for Memory and Settings endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.middleware import get_current_user
from backend.app.db.database import get_db
from backend.app.memory.service import MemoryService
from backend.app.schemas.memory import (
    MemoryCreateRequest,
    MemoryListResponse,
    MemoryResponse,
    MemorySearchItem,
    MemorySearchResponse,
    MemorySettingsResponse,
    MemorySettingsUpdateRequest,
    MemorySourceResponse,
    MemoryUpdateRequest,
)

router = APIRouter(tags=["memory"])


def _to_memory_response(mem_db) -> MemoryResponse:
    """Helper to convert MemoryDB to Pydantic MemoryResponse."""
    sources = [
        MemorySourceResponse(
            id=s.id,
            source_type=s.source_type,
            source_id=s.source_id,
            source_text=s.source_text,
            created_at=s.created_at,
        )
        for s in getattr(mem_db, "sources", [])
    ]
    return MemoryResponse(
        id=mem_db.id,
        user_id=mem_db.user_id,
        project_id=mem_db.project_id,
        conversation_id=mem_db.conversation_id,
        memory_type=mem_db.memory_type,
        content=mem_db.content,
        summary=mem_db.summary,
        importance=mem_db.importance,
        confidence=mem_db.confidence,
        status=mem_db.status,
        created_at=mem_db.created_at,
        updated_at=mem_db.updated_at,
        last_accessed_at=mem_db.last_accessed_at,
        expires_at=mem_db.expires_at,
        sources=sources,
    )


# ─── 1. Memory CRUD Endpoints ────────────────────────────────────────────────

@router.get("/memory", response_model=MemoryListResponse)
async def list_memories(
    memory_type: Optional[str] = Query(None, description="Category filter"),
    status_filter: Optional[str] = Query("active", alias="status"),
    project_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """List persistent memories for the current user."""
    service = MemoryService(session)
    memories = await service.list_memories(
        user_id=current_user["user_id"],
        project_id=project_id,
        memory_type=memory_type,
        status=status_filter if status_filter != "all" else None,
        limit=limit,
        offset=offset,
    )
    return MemoryListResponse(
        total=len(memories),
        memories=[_to_memory_response(m) for m in memories],
    )


@router.post("/memory", response_model=MemoryResponse, status_code=status.HTTP_201_CREATED)
async def create_memory(
    data: MemoryCreateRequest,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Create and persist a new memory entry."""
    service = MemoryService(session)
    mem_db = await service.create_memory(
        content=data.content,
        user_id=current_user["user_id"],
        memory_type=data.memory_type,
        project_id=data.project_id,
        conversation_id=data.conversation_id,
        importance=data.importance,
        confidence=data.confidence,
        source_type=data.source_type,
        meta_info=data.meta_info,
    )
    if not mem_db:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Memory could not be created (rejected by security policy, contains secrets, or memory is disabled).",
        )
    return _to_memory_response(mem_db)


@router.get("/memory/search", response_model=MemorySearchResponse)
async def search_memories(
    q: str = Query(..., min_length=1, description="Search query"),
    project_id: Optional[str] = Query(None),
    limit: int = Query(8, ge=1, le=20),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Semantic and keyword hybrid search over stored memories."""
    service = MemoryService(session)
    scored = await service.search_memories(
        query=q,
        user_id=current_user["user_id"],
        project_id=project_id,
        top_k=limit,
    )
    results = [
        MemorySearchItem(
            id=sm.memory.id,
            content=sm.memory.content,
            memory_type=sm.memory.memory_type.value,
            importance=sm.memory.importance,
            confidence=sm.memory.confidence,
            semantic_score=sm.semantic_score,
            keyword_score=sm.keyword_score,
            hybrid_score=sm.hybrid_score,
        )
        for sm in scored
    ]
    return MemorySearchResponse(query=q, total=len(results), results=results)


@router.get("/memory/{memory_id}", response_model=MemoryResponse)
async def get_memory(
    memory_id: str,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Get single memory by ID."""
    service = MemoryService(session)
    mem_db = await service.get_memory(memory_id, user_id=current_user["user_id"])
    if not mem_db or mem_db.status == "deleted":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found.")
    return _to_memory_response(mem_db)


@router.patch("/memory/{memory_id}", response_model=MemoryResponse)
async def update_memory(
    memory_id: str,
    data: MemoryUpdateRequest,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Update memory fields."""
    service = MemoryService(session)
    updates = data.model_dump(exclude_unset=True)
    mem_db = await service.update_memory(memory_id, user_id=current_user["user_id"], **updates)
    if not mem_db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found.")
    return _to_memory_response(mem_db)


@router.delete("/memory/{memory_id}")
async def delete_memory(
    memory_id: str,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Soft-delete memory and deactivate from vector retrieval."""
    service = MemoryService(session)
    deleted = await service.delete_memory(memory_id, user_id=current_user["user_id"])
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found.")
    return {"deleted": True, "id": memory_id}


# ─── 2. Settings Endpoints ───────────────────────────────────────────────────

@router.get("/settings/memory", response_model=MemorySettingsResponse)
async def get_memory_settings(
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Get user's memory configuration settings."""
    service = MemoryService(session)
    settings_db = await service.get_settings(user_id=current_user["user_id"])
    return MemorySettingsResponse(
        user_id=settings_db.user_id,
        enabled=settings_db.enabled,
        min_importance=settings_db.min_importance,
        min_confidence=settings_db.min_confidence,
        max_memories=settings_db.max_memories,
        updated_at=settings_db.updated_at,
    )


@router.patch("/settings/memory", response_model=MemorySettingsResponse)
async def update_memory_settings(
    data: MemorySettingsUpdateRequest,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Update user memory settings (enable/disable, thresholds)."""
    service = MemoryService(session)
    updates = data.model_dump(exclude_unset=True)
    settings_db = await service.update_settings(user_id=current_user["user_id"], **updates)
    return MemorySettingsResponse(
        user_id=settings_db.user_id,
        enabled=settings_db.enabled,
        min_importance=settings_db.min_importance,
        min_confidence=settings_db.min_confidence,
        max_memories=settings_db.max_memories,
        updated_at=settings_db.updated_at,
    )
