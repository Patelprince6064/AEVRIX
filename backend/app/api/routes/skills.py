"""API routes for Phase 16 Skills System."""
import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import asyncio

from backend.app.db.database import get_db
from backend.app.auth.middleware import get_current_user
from backend.app.skills.definition import SkillDefinition, SkillCategory, SkillStatus, SkillOwner, SkillPermissions
from backend.app.skills.registry import get_skill_registry
from backend.app.skills.executor import SkillExecutor, SkillExecutionEvent
from backend.app.skills.discovery import SkillDiscovery
from backend.app.skills.builtin.skills import get_builtin_skills
from backend.app.schemas.skills import (
    SkillCreateRequest, SkillUpdateRequest, SkillExecuteRequest,
    SkillResponse, SkillListResponse, SkillExecutionResponse,
    SkillDiscoveryResponse, SkillValidateResponse,
)
from backend.app.core.logging import logger

router = APIRouter(prefix="/skills", tags=["skills"])

_skill_executor = SkillExecutor()
_skill_discovery = SkillDiscovery()


def _skill_to_response(skill: SkillDefinition) -> SkillResponse:
    return SkillResponse(
        id=skill.id,
        user_id=skill.user_id,
        name=skill.name,
        slug=skill.slug,
        description=skill.description,
        category=skill.category.value,
        version=skill.version,
        status=skill.status.value,
        owner=skill.owner.value,
        configuration=skill.configuration,
        required_tools=skill.required_tools,
        required_agents=skill.required_agents,
        workflow_id=skill.workflow_id,
        permissions=skill.permissions.to_dict(),
        input_schema=skill.input_schema,
        output_schema=skill.output_schema,
        is_system=skill.is_system,
        enabled=skill.enabled,
        max_depth=skill.max_depth,
        max_retries=skill.max_retries,
        timeout_seconds=skill.timeout_seconds,
        created_at=skill.created_at.isoformat() if skill.created_at else None,
        updated_at=skill.updated_at.isoformat() if skill.updated_at else None,
    )


# ------------------------------------------------------------------
# Fixed-path routes (must come before /{skill_id})
# ------------------------------------------------------------------

@router.post(
    "/",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new skill",
)
async def create_skill(
    body: SkillCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    registry = get_skill_registry()
    slug = body.name.lower().replace(" ", "-").replace("_", "-")
    slug = "".join(c for c in slug if c.isalnum() or c in "-_")
    slug = slug[:200]

    skill = SkillDefinition(
        user_id=current_user["user_id"],
        name=body.name,
        slug=slug,
        description=body.description,
        category=SkillCategory(body.category) if body.category in [c.value for c in SkillCategory] else SkillCategory.GENERAL,
        version=body.version,
        status=SkillStatus.DRAFT,
        owner=SkillOwner.USER,
        configuration=body.configuration,
        required_tools=body.required_tools,
        required_agents=body.required_agents,
        workflow_id=body.workflow_id,
        permissions=SkillPermissions(
            allowed_tools=body.permissions.allowed_tools,
            denied_tools=body.permissions.denied_tools,
            allowed_agents=body.permissions.allowed_agents,
            denied_agents=body.permissions.denied_agents,
            max_model_calls=body.permissions.max_model_calls,
            max_tool_calls=body.permissions.max_tool_calls,
        ),
        input_schema=body.input_schema,
        output_schema=body.output_schema,
        max_depth=body.max_depth,
        max_retries=body.max_retries,
        timeout_seconds=body.timeout_seconds,
    )

    success, saved_skill, errors = await registry.register_skill(skill, db, current_user["user_id"])
    if not success:
        raise HTTPException(
            status_code=422,
            detail={
                "code": "VALIDATION_ERROR",
                "message": "Skill validation failed",
                "details": [e.to_dict() for e in errors],
            },
        )
    return _skill_to_response(saved_skill)


@router.get("/", summary="List skills for the current user")
async def list_skills(
    category: Optional[str] = Query(None),
    include_disabled: bool = Query(False),
    include_system: bool = Query(True),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    registry = get_skill_registry()
    skills = await registry.list_skills(
        db,
        user_id=current_user["user_id"],
        category=category,
        include_system=include_system,
        include_disabled=include_disabled,
    )
    items = [_skill_to_response(s) for s in skills]
    return SkillListResponse(items=items, total=len(items))


@router.post("/discover", summary="Discover skills matching a request")
async def discover_skills(
    body: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    request_text = body.get("request", "")
    if not request_text:
        raise HTTPException(status_code=422, detail={"code": "VALIDATION_ERROR", "message": "Request text is required"})

    registry = get_skill_registry()
    skills = await registry.list_skills(db, user_id=current_user["user_id"])

    matches = _skill_discovery.find_matching_skills(request_text, skills)
    best = _skill_discovery.auto_select_skill(request_text, skills)

    results = []
    for skill, score in matches:
        results.append({
            "skill": _skill_to_response(skill).model_dump(),
            "confidence": score,
        })

    best_match = None
    best_confidence = None
    if best:
        best_match = _skill_to_response(best[0]).model_dump()
        best_confidence = best[1]

    return SkillDiscoveryResponse(
        skills=results,
        request=request_text,
        best_match=best_match,
        confidence=best_confidence,
    )


@router.post("/validate", summary="Validate a skill definition")
async def validate_skill(
    body: SkillCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    slug = body.name.lower().replace(" ", "-").replace("_", "-")
    slug = "".join(c for c in slug if c.isalnum() or c in "-_")

    skill = SkillDefinition(
        name=body.name,
        slug=slug,
        description=body.description,
        category=SkillCategory(body.category) if body.category in [c.value for c in SkillCategory] else SkillCategory.GENERAL,
        version=body.version,
        required_tools=body.required_tools,
        required_agents=body.required_agents,
        permissions=SkillPermissions(
            allowed_tools=body.permissions.allowed_tools,
            denied_tools=body.permissions.denied_tools,
            max_model_calls=body.permissions.max_model_calls,
            max_tool_calls=body.permissions.max_tool_calls,
        ),
        input_schema=body.input_schema,
        output_schema=body.output_schema,
        max_depth=body.max_depth,
        max_retries=body.max_retries,
        timeout_seconds=body.timeout_seconds,
    )

    registry = get_skill_registry()
    is_valid, errors = registry.validator.validate(skill)

    return SkillValidateResponse(
        valid=is_valid,
        errors=[e.to_dict() for e in errors],
    )


@router.post("/initialize-system", summary="Initialize built-in system skills")
async def initialize_system_skills(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    if current_user.get("role") not in ("admin", "super_admin"):
        raise HTTPException(status_code=403, detail={"code": "AUTHORIZATION_ERROR", "message": "Admin access required"})

    registry = get_skill_registry()
    builtin_skills = get_builtin_skills()
    registered = 0
    skipped = 0

    for skill in builtin_skills:
        existing = await registry.get_skill(skill.id, db)
        if existing:
            skipped += 1
            continue
        success, _, errors = await registry.register_skill(skill, db)
        if success:
            registered += 1
        else:
            logger.warning("Failed to register system skill %s: %s", skill.slug, errors)

    return {
        "registered": registered,
        "skipped": skipped,
        "total": len(builtin_skills),
    }


# ------------------------------------------------------------------
# Parameterized routes (after fixed paths)
# ------------------------------------------------------------------

@router.get("/{skill_id}", summary="Get skill details")
async def get_skill(
    skill_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    registry = get_skill_registry()
    skill = await registry.get_skill(skill_id, db, current_user["user_id"])
    if not skill:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Skill not found"})
    return _skill_to_response(skill)


@router.put("/{skill_id}", summary="Update a skill")
async def update_skill(
    skill_id: str,
    body: SkillUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    registry = get_skill_registry()
    updates = body.model_dump(exclude_none=True)
    if "permissions" in updates and updates["permissions"] is not None:
        updates["permissions"] = updates["permissions"].to_dict()
    if "category" in updates:
        try:
            updates["category"] = SkillCategory(updates["category"])
        except ValueError:
            pass

    skill = await registry.update_skill(skill_id, updates, db, current_user["user_id"])
    if not skill:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Skill not found or cannot be updated"})
    return _skill_to_response(skill)


@router.delete("/{skill_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a skill")
async def delete_skill(
    skill_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    registry = get_skill_registry()
    deleted = await registry.delete_skill(skill_id, db, current_user["user_id"])
    if not deleted:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Skill not found or is a system skill"})
    return None


@router.post("/{skill_id}/enable", summary="Enable a skill")
async def enable_skill(
    skill_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    registry = get_skill_registry()
    enabled = await registry.enable_skill(skill_id, db, current_user["user_id"])
    if not enabled:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Skill not found"})
    return {"status": "enabled", "skill_id": skill_id}


@router.post("/{skill_id}/disable", summary="Disable a skill")
async def disable_skill(
    skill_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    registry = get_skill_registry()
    disabled = await registry.disable_skill(skill_id, db, current_user["user_id"])
    if not disabled:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Skill not found"})
    return {"status": "disabled", "skill_id": skill_id}


@router.post("/{skill_id}/execute", summary="Execute a skill")
async def execute_skill(
    skill_id: str,
    body: SkillExecuteRequest,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    registry = get_skill_registry()
    skill = await registry.get_skill(skill_id, db, current_user["user_id"])
    if not skill:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "Skill not found"})
    if not skill.enabled or skill.status != SkillStatus.ACTIVE:
        raise HTTPException(status_code=400, detail={"code": "SKILL_DISABLED", "message": "Skill is disabled"})

    has_perm = await registry.check_permissions(skill)
    if not has_perm:
        raise HTTPException(status_code=403, detail={"code": "PERMISSION_DENIED", "message": "Skill lacks required permissions"})

    result = await _skill_executor.execute_skill(
        skill=skill,
        input_data=body.input,
        user_id=current_user["user_id"],
        db=db,
        conversation_id=body.conversation_id,
    )
    return result


@router.get("/{skill_id}/executions/{exec_id}/stream", summary="Stream skill execution events")
async def stream_skill_execution(
    skill_id: str,
    exec_id: str,
    current_user: dict = Depends(get_current_user),
):
    async def event_generator():
        async for event in _skill_executor.stream_events(exec_id):
            yield event.to_sse()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
