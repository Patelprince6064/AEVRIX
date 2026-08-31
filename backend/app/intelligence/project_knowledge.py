"""Project-level knowledge management."""
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nova.intelligence.project_knowledge")


class ProjectEntityType(str, Enum):
    DOCUMENT = "document"
    DECISION = "decision"
    TASK = "task"
    WORKFLOW = "workflow"
    TECHNOLOGY = "technology"
    ARCHITECTURE = "architecture"
    FILE = "file"
    MEMORY = "memory"


@dataclass
class ProjectEntity:
    id: str
    project_id: str
    entity_type: ProjectEntityType
    name: str
    content: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""
    status: str = "active"

    def __post_init__(self):
        now = datetime.now(tz=timezone.utc).isoformat()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = now


@dataclass
class ProjectStats:
    project_id: str
    document_count: int = 0
    decision_count: int = 0
    task_count: int = 0
    workflow_count: int = 0
    technology_count: int = 0
    memory_count: int = 0
    recent_activities: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class ProjectKnowledgeResult:
    project_id: str
    entities: List[ProjectEntity]
    total_count: int
    entity_type: Optional[ProjectEntityType] = None


class ProjectKnowledgeManager:
    """Manages project-level knowledge: documents, decisions, tasks, workflows, technologies."""

    def __init__(self):
        self._projects: Dict[str, Dict[str, ProjectEntity]] = {}

    def get_or_create_project(self, project_id: str) -> Dict[str, ProjectEntity]:
        if project_id not in self._projects:
            self._projects[project_id] = {}
        return self._projects[project_id]

    def add_entity(
        self,
        project_id: str,
        entity_type: ProjectEntityType,
        name: str,
        content: str = "",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ProjectEntity:
        project = self.get_or_create_project(project_id)
        entity_id = f"{project_id}_{entity_type.value}_{len(project)}"

        entity = ProjectEntity(
            id=entity_id,
            project_id=project_id,
            entity_type=entity_type,
            name=name,
            content=content,
            metadata=metadata or {},
        )

        project[entity_id] = entity
        logger.info(f"Added {entity_type.value} '{name}' to project {project_id}")
        return entity

    def get_entity(self, project_id: str, entity_id: str) -> Optional[ProjectEntity]:
        project = self._projects.get(project_id, {})
        return project.get(entity_id)

    def update_entity(
        self,
        project_id: str,
        entity_id: str,
        content: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        status: Optional[str] = None,
    ) -> Optional[ProjectEntity]:
        entity = self.get_entity(project_id, entity_id)
        if not entity:
            return None

        if content is not None:
            entity.content = content
        if metadata:
            entity.metadata.update(metadata)
        if status:
            entity.status = status
        entity.updated_at = datetime.now(tz=timezone.utc).isoformat()

        return entity

    def delete_entity(self, project_id: str, entity_id: str) -> bool:
        project = self._projects.get(project_id, {})
        if entity_id in project:
            del project[entity_id]
            return True
        return False

    def search_project(
        self,
        project_id: str,
        query: str,
        entity_type: Optional[ProjectEntityType] = None,
        limit: int = 20,
    ) -> ProjectKnowledgeResult:
        project = self.get_or_create_project(project_id)
        query_lower = query.lower()
        results = []

        for entity in project.values():
            if entity.status != "active":
                continue
            if entity_type and entity.entity_type != entity_type:
                continue

            score = 0.0
            if query_lower in entity.name.lower():
                score += 0.5
            if query_lower in entity.content.lower():
                score += 0.3
            for key, val in entity.metadata.items():
                if query_lower in str(val).lower():
                    score += 0.2

            if score > 0:
                results.append((score, entity))

        results.sort(key=lambda x: x[0], reverse=True)
        entities = [e for _, e in results[:limit]]

        return ProjectKnowledgeResult(
            project_id=project_id,
            entities=entities,
            total_count=len(entities),
            entity_type=entity_type,
        )

    def get_project_stats(self, project_id: str) -> ProjectStats:
        project = self.get_or_create_project(project_id)
        stats = ProjectStats(project_id=project_id)

        for entity in project.values():
            if entity.status != "active":
                continue
            if entity.entity_type == ProjectEntityType.DOCUMENT:
                stats.document_count += 1
            elif entity.entity_type == ProjectEntityType.DECISION:
                stats.decision_count += 1
            elif entity.entity_type == ProjectEntityType.TASK:
                stats.task_count += 1
            elif entity.entity_type == ProjectEntityType.WORKFLOW:
                stats.workflow_count += 1
            elif entity.entity_type == ProjectEntityType.TECHNOLOGY:
                stats.technology_count += 1
            elif entity.entity_type == ProjectEntityType.MEMORY:
                stats.memory_count += 1

        recent = sorted(
            project.values(),
            key=lambda e: e.updated_at,
            reverse=True,
        )[:10]

        stats.recent_activities = [
            {
                "type": e.entity_type.value,
                "name": e.name,
                "status": e.status,
                "updated_at": e.updated_at,
            }
            for e in recent
        ]

        return stats

    def get_project_context(self, project_id: str) -> str:
        stats = self.get_project_stats(project_id)
        lines = [f"Project: {project_id}"]
        lines.append(f"Documents: {stats.document_count}")
        lines.append(f"Decisions: {stats.decision_count}")
        lines.append(f"Tasks: {stats.task_count}")
        lines.append(f"Workflows: {stats.workflow_count}")
        lines.append(f"Technologies: {stats.technology_count}")

        if stats.recent_activities:
            lines.append("\nRecent:")
            for activity in stats.recent_activities[:5]:
                lines.append(f"  - [{activity['type']}] {activity['name']} ({activity['status']})")

        return "\n".join(lines)

    def list_projects(self) -> List[str]:
        return list(self._projects.keys())
