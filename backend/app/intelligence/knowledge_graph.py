"""Knowledge graph support for relational knowledge."""
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger("nova.intelligence.knowledge_graph")


class EntityType(str, Enum):
    USER = "user"
    PROJECT = "project"
    DOCUMENT = "document"
    TASK = "task"
    WORKFLOW = "workflow"
    AGENT = "agent"
    TOOL = "tool"
    CONCEPT = "concept"
    TECHNOLOGY = "technology"
    DECISION = "decision"
    FILE = "file"


class RelationshipType(str, Enum):
    OWNS = "owns"
    CONTAINS = "contains"
    USES = "uses"
    PRODUCED = "produced"
    REFERENCES = "references"
    AFFECTS = "affects"
    DEPENDS_ON = "depends_on"
    IMPLEMENTS = "implements"
    RELATED_TO = "related_to"
    CREATED_BY = "created_by"
    MODIFIED_BY = "modified_by"


@dataclass
class GraphEntity:
    id: str
    entity_type: EntityType
    name: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: str = ""
    updated_at: str = ""

    def __hash__(self):
        return hash(self.id)


@dataclass
class GraphRelationship:
    id: str
    source_id: str
    target_id: str
    relationship_type: RelationshipType
    metadata: Dict[str, Any] = field(default_factory=dict)
    weight: float = 1.0

    def __hash__(self):
        return hash(self.id)


@dataclass
class GraphPath:
    entities: List[GraphEntity]
    relationships: List[GraphRelationship]
    total_weight: float = 0.0


@dataclass
class GraphQueryResult:
    entities: List[GraphEntity]
    relationships: List[GraphRelationship]
    paths: List[GraphPath] = field(default_factory=list)


class KnowledgeGraph:
    """In-memory knowledge graph for relational knowledge."""

    def __init__(self):
        self._entities: Dict[str, GraphEntity] = {}
        self._relationships: Dict[str, GraphRelationship] = {}
        self._adjacency: Dict[str, Set[str]] = {}

    def add_entity(self, entity: GraphEntity) -> None:
        self._entities[entity.id] = entity
        if entity.id not in self._adjacency:
            self._adjacency[entity.id] = set()

    def add_relationship(self, relationship: GraphRelationship) -> None:
        self._relationships[relationship.id] = relationship
        if relationship.source_id not in self._adjacency:
            self._adjacency[relationship.source_id] = set()
        self._adjacency[relationship.source_id].add(relationship.id)
        if relationship.target_id not in self._adjacency:
            self._adjacency[relationship.target_id] = set()

    def get_entity(self, entity_id: str) -> Optional[GraphEntity]:
        return self._entities.get(entity_id)

    def get_relationship(self, rel_id: str) -> Optional[GraphRelationship]:
        return self._relationships.get(rel_id)

    def get_neighbors(
        self,
        entity_id: str,
        relationship_type: Optional[RelationshipType] = None,
        direction: str = "both",
    ) -> List[Tuple[GraphEntity, GraphRelationship]]:
        results = []
        rel_ids = self._adjacency.get(entity_id, set())

        for rel_id in rel_ids:
            rel = self._relationships.get(rel_id)
            if not rel:
                continue
            if relationship_type and rel.relationship_type != relationship_type:
                continue

            if direction == "outgoing" and rel.source_id == entity_id:
                neighbor_id = rel.target_id
            elif direction == "incoming" and rel.target_id == entity_id:
                neighbor_id = rel.source_id
            elif direction == "both":
                neighbor_id = rel.target_id if rel.source_id == entity_id else rel.source_id
            else:
                continue

            neighbor = self._entities.get(neighbor_id)
            if neighbor:
                results.append((neighbor, rel))

        return results

    def find_paths(
        self,
        start_id: str,
        end_id: str,
        max_depth: int = 4,
    ) -> List[GraphPath]:
        paths: List[GraphPath] = []
        self._dfs_paths(start_id, end_id, max_depth, [], [], set(), paths)
        return paths

    def _dfs_paths(
        self,
        current_id: str,
        target_id: str,
        max_depth: int,
        path_entities: List[GraphEntity],
        path_rels: List[GraphRelationship],
        visited: Set[str],
        results: List[GraphPath],
    ) -> None:
        if len(results) >= 5:
            return
        if current_id == target_id and path_entities:
            results.append(GraphPath(
                entities=list(path_entities),
                relationships=list(path_rels),
                total_weight=sum(r.weight for r in path_rels),
            ))
            return
        if max_depth <= 0 or current_id in visited:
            return

        visited.add(current_id)
        entity = self._entities.get(current_id)
        if entity:
            path_entities.append(entity)

        for neighbor, rel in self.get_neighbors(current_id):
            path_rels.append(rel)
            self._dfs_paths(
                neighbor.id, target_id, max_depth - 1,
                path_entities, path_rels, visited, results,
            )
            path_rels.pop()

        if entity and path_entities and path_entities[-1].id == current_id:
            path_entities.pop()
        visited.discard(current_id)

    def query_entity_type(
        self,
        entity_type: EntityType,
        limit: int = 50,
    ) -> List[GraphEntity]:
        results = [e for e in self._entities.values() if e.entity_type == entity_type]
        return results[:limit]

    def query_relationships(
        self,
        source_id: Optional[str] = None,
        target_id: Optional[str] = None,
        relationship_type: Optional[RelationshipType] = None,
    ) -> List[GraphRelationship]:
        results = []
        for rel in self._relationships.values():
            if source_id and rel.source_id != source_id:
                continue
            if target_id and rel.target_id != target_id:
                continue
            if relationship_type and rel.relationship_type != relationship_type:
                continue
            results.append(rel)
        return results

    def remove_entity(self, entity_id: str) -> bool:
        if entity_id not in self._entities:
            return False

        rel_ids_to_remove = set()
        for rel_id, rel in self._relationships.items():
            if rel.source_id == entity_id or rel.target_id == entity_id:
                rel_ids_to_remove.add(rel_id)

        for rel_id in rel_ids_to_remove:
            del self._relationships[rel_id]

        del self._entities[entity_id]
        self._adjacency.pop(entity_id, None)
        for adj_set in self._adjacency.values():
            adj_set -= rel_ids_to_remove

        return True

    def get_entity_count(self) -> int:
        return len(self._entities)

    def get_relationship_count(self) -> int:
        return len(self._relationships)
