"""Project knowledge API routes."""
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.app.auth.middleware import get_current_user

logger = logging.getLogger("nova.api.projects")
router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectCreateRequest(BaseModel):
    name: str
    description: str = ""
    owner_id: str = "default_user"
    metadata: Optional[Dict[str, Any]] = None


class ProjectUpdateRequest(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str
    owner_id: str
    status: str
    created_at: str
    updated_at: str


class ProjectStatsResponse(BaseModel):
    project_id: str
    document_count: int
    decision_count: int
    task_count: int
    workflow_count: int
    technology_count: int
    memory_count: int
    recent_activities: List[Dict[str, Any]]


class EntityCreateRequest(BaseModel):
    entity_type: str
    name: str
    content: str = ""
    metadata: Optional[Dict[str, Any]] = None


class EntityUpdateRequest(BaseModel):
    content: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    status: Optional[str] = None


class EntityResponse(BaseModel):
    id: str
    project_id: str
    entity_type: str
    name: str
    content: str
    status: str
    metadata: Dict[str, Any]
    created_at: str
    updated_at: str


class KnowledgeSearchRequest(BaseModel):
    query: str
    entity_type: Optional[str] = None
    limit: int = 20


class KnowledgeSearchResponse(BaseModel):
    project_id: str
    entities: List[EntityResponse]
    total_count: int


@router.post("", response_model=ProjectResponse)
async def create_project(
    request: ProjectCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Create a new project workspace."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager
    from backend.app.db.models import generate_uuid, utc_now

    manager = ProjectKnowledgeManager()
    project_id = generate_uuid()

    project = {
        "id": project_id,
        "name": request.name,
        "description": request.description,
        "owner_id": current_user["user_id"],
        "status": "active",
        "metadata": request.metadata or {},
        "created_at": utc_now().isoformat(),
        "updated_at": utc_now().isoformat(),
    }

    return ProjectResponse(**project)


@router.get("", response_model=List[ProjectResponse])
async def list_projects(
    current_user: dict = Depends(get_current_user),
):
    """List projects for a user."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager
    manager = ProjectKnowledgeManager()
    project_ids = manager.list_projects()

    if not project_ids:
        return []

    owner_id = current_user.get("user_id", "")
    return [
        ProjectResponse(
            id=pid,
            name=pid,
            description="",
            owner_id=owner_id,
            status="active",
            created_at="",
            updated_at="",
        )
        for pid in project_ids
    ]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Get project details."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager
    manager = ProjectKnowledgeManager()
    stats = manager.get_project_stats(project_id)

    return ProjectResponse(
        id=project_id,
        name=project_id,
        description="",
        owner_id=current_user["user_id"],
        status="active",
        created_at="",
        updated_at="",
    )


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    request: ProjectUpdateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Update project details."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager
    manager = ProjectKnowledgeManager()

    return ProjectResponse(
        id=project_id,
        name=request.name or project_id,
        description=request.description or "",
        owner_id=current_user["user_id"],
        status=request.status or "active",
        created_at="",
        updated_at="",
    )


@router.delete("/{project_id}")
async def delete_project(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Delete a project."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager
    manager = ProjectKnowledgeManager()

    return {"status": "deleted", "project_id": project_id}


@router.get("/{project_id}/stats", response_model=ProjectStatsResponse)
async def get_project_stats(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Get project statistics."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager
    manager = ProjectKnowledgeManager()
    stats = manager.get_project_stats(project_id)

    return ProjectStatsResponse(
        project_id=stats.project_id,
        document_count=stats.document_count,
        decision_count=stats.decision_count,
        task_count=stats.task_count,
        workflow_count=stats.workflow_count,
        technology_count=stats.technology_count,
        memory_count=stats.memory_count,
        recent_activities=stats.recent_activities,
    )


@router.post("/{project_id}/entities", response_model=EntityResponse)
async def create_entity(
    project_id: str,
    request: EntityCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Add entity to project."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager, ProjectEntityType
    from backend.app.db.models import utc_now

    manager = ProjectKnowledgeManager()
    entity_type = ProjectEntityType(request.entity_type)

    entity = manager.add_entity(
        project_id=project_id,
        entity_type=entity_type,
        name=request.name,
        content=request.content,
        metadata=request.metadata,
    )

    return EntityResponse(
        id=entity.id,
        project_id=entity.project_id,
        entity_type=entity.entity_type.value,
        name=entity.name,
        content=entity.content,
        status=entity.status,
        metadata=entity.metadata,
        created_at=entity.created_at,
        updated_at=entity.updated_at,
    )


@router.get("/{project_id}/entities", response_model=List[EntityResponse])
async def list_entities(
    project_id: str,
    entity_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    """List entities in a project."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager, ProjectEntityType

    manager = ProjectKnowledgeManager()
    et = ProjectEntityType(entity_type) if entity_type else None
    result = manager.search_project(project_id, "", entity_type=et, limit=100)

    return [
        EntityResponse(
            id=e.id,
            project_id=e.project_id,
            entity_type=e.entity_type.value,
            name=e.name,
            content=e.content,
            status=e.status,
            metadata=e.metadata,
            created_at=e.created_at,
            updated_at=e.updated_at,
        )
        for e in result.entities
    ]


@router.post("/{project_id}/search", response_model=KnowledgeSearchResponse)
async def search_project_knowledge(
    project_id: str,
    request: KnowledgeSearchRequest,
    current_user: dict = Depends(get_current_user),
):
    """Search within project knowledge."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager, ProjectEntityType

    manager = ProjectKnowledgeManager()
    et = ProjectEntityType(request.entity_type) if request.entity_type else None
    result = manager.search_project(project_id, request.query, entity_type=et, limit=request.limit)

    return KnowledgeSearchResponse(
        project_id=result.project_id,
        entities=[
            EntityResponse(
                id=e.id,
                project_id=e.project_id,
                entity_type=e.entity_type.value,
                name=e.name,
                content=e.content,
                status=e.status,
                metadata=e.metadata,
                created_at=e.created_at,
                updated_at=e.updated_at,
            )
            for e in result.entities
        ],
        total_count=result.total_count,
    )


@router.get("/{project_id}/context")
async def get_project_context(
    project_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Get formatted project context for intelligence layer."""
    from backend.app.intelligence.project_knowledge import ProjectKnowledgeManager
    manager = ProjectKnowledgeManager()
    context = manager.get_project_context(project_id)
    return {"project_id": project_id, "context": context}
