"""FastAPI route handlers for Memory and Settings endpoints."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.auth.middleware import get_current_user
from backend.app.db.database import get_db
from backend.app.memory.service import MemoryService
from backend.app.schemas.memory import (
    MemoryAuditLogListResponse,
    MemoryAuditLogResponse,
    MemoryCreateRequest,
    MemoryForgetRequest,
    MemoryForgetResponse,
    MemoryListResponse,
    MemoryResponse,
    MemorySearchItem,
    MemorySearchResponse,
    MemorySettingsResponse,
    MemorySettingsUpdateRequest,
    MemorySourceResponse,
    MemoryStatsResponse,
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
        importance=mem_db.importance or 0.5,
        confidence=mem_db.confidence or 0.5,
        importance_level=getattr(mem_db, "importance_level", None) or "medium",
        status=mem_db.status or "active",
        version=getattr(mem_db, "version", None) or 1,
        access_count=getattr(mem_db, "access_count", None) or 0,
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
    try:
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
    except Exception as e:
        from backend.app.core.logging import logger
        logger.warning("list_memories failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to list memories: {e}")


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
        expires_days=data.expires_days,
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


# ─── Phase 17: Forget, Audit, Stats (BEFORE parameterized routes) ────────────

@router.post("/memory/forget", response_model=MemoryForgetResponse)
async def forget_memories(
    data: MemoryForgetRequest,
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Forget memories by topic, project, specific ID, or all."""
    service = MemoryService(session)
    user_id = current_user["user_id"]

    if data.forget_all:
        count = await service.forget_all(user_id)
        return MemoryForgetResponse(forgotten_count=count, message=f"Forgotten {count} memories.")

    if data.memory_id:
        deleted = await service.forget_memory(data.memory_id, user_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found.")
        return MemoryForgetResponse(forgotten_count=1, message="Memory forgotten.")

    if data.topic:
        count = await service.forget_by_topic(user_id, data.topic)
        return MemoryForgetResponse(forgotten_count=count, message=f"Forgotten {count} memories matching '{data.topic}'.")

    if data.project_id:
        count = await service.forget_by_project(user_id, data.project_id)
        return MemoryForgetResponse(forgotten_count=count, message=f"Forgotten {count} memories for project '{data.project_id}'.")

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Provide topic, project_id, memory_id, or forget_all=true.",
    )


@router.get("/memory/audit", response_model=MemoryAuditLogListResponse)
async def get_audit_log(
    memory_id: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Get memory audit log for the current user."""
    service = MemoryService(session)
    entries = await service.get_audit_log(
        user_id=current_user["user_id"],
        memory_id=memory_id,
        action=action,
        limit=limit,
    )
    return MemoryAuditLogListResponse(
        total=len(entries),
        entries=[
            MemoryAuditLogResponse(
                id=e.id,
                memory_id=e.memory_id,
                user_id=e.user_id,
                action=e.action,
                source=e.source,
                details=e.details,
                created_at=e.created_at,
            )
            for e in entries
        ],
    )


@router.get("/memory/stats", response_model=MemoryStatsResponse)
async def get_memory_stats(
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Get memory statistics for the current user."""
    service = MemoryService(session)
    stats = await service.get_memory_stats(current_user["user_id"])
    return MemoryStatsResponse(**stats)


# ─── Parameterized Memory Routes ─────────────────────────────────────────────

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


# ─── Settings Endpoints ───────────────────────────────────────────────────

@router.get("/settings/memory", response_model=MemorySettingsResponse)
async def get_memory_settings(
    current_user: dict = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Get user's memory configuration settings."""
    try:
        service = MemoryService(session)
        settings_db = await service.get_settings(user_id=current_user["user_id"])
        return MemorySettingsResponse(
            user_id=settings_db.user_id,
            enabled=settings_db.enabled,
            automatic_memory=getattr(settings_db, "automatic_memory", None) or True,
            min_importance=settings_db.min_importance,
            min_confidence=settings_db.min_confidence,
            max_memories=settings_db.max_memories,
            max_memory_tokens=getattr(settings_db, "max_memory_tokens", None) or 2000,
            updated_at=settings_db.updated_at,
        )
    except Exception as e:
        from backend.app.core.logging import logger
        logger.warning("get_memory_settings failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Failed to get memory settings: {e}")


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
        automatic_memory=getattr(settings_db, "automatic_memory", True),
        min_importance=settings_db.min_importance,
        min_confidence=settings_db.min_confidence,
        max_memories=settings_db.max_memories,
        max_memory_tokens=getattr(settings_db, "max_memory_tokens", 2000),
        updated_at=settings_db.updated_at,
    )
