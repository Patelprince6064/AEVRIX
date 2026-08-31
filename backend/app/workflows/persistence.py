"""Workflow persistence helpers - bridges in-memory state with database."""
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, TYPE_CHECKING

from backend.app.core.logging import logger

if TYPE_CHECKING:
    from backend.app.workflows.definition import WorkflowDefinition


class WorkflowPersistence:
    """Helper for serializing/deserializing workflow data to/from DB format."""

    @staticmethod
    def workflow_to_db_record(definition: 'WorkflowDefinition') -> Dict[str, Any]:
        """Convert WorkflowDefinition to DB-compatible dict."""
        return {
            "id": definition.id,
            "name": definition.name,
            "description": definition.description,
            "status": "draft",
            "timezone": definition.trigger.timezone,
            "definition": json.dumps(definition.to_dict()),
            "version": definition.version,
        }

    @staticmethod
    def db_record_to_workflow(record: Dict[str, Any]) -> Optional['WorkflowDefinition']:
        """Convert DB record to WorkflowDefinition."""
        try:
            from backend.app.workflows.definition import WorkflowDefinition
            defn_json = record.get("definition", "{}")
            if isinstance(defn_json, str):
                defn_data = json.loads(defn_json)
            else:
                defn_data = defn_json
            defn = WorkflowDefinition.from_dict(defn_data)
            defn.id = record.get("id", defn.id)
            return defn
        except Exception as e:
            logger.error(f"Failed to deserialize workflow: {e}")
            return None

    @staticmethod
    def execution_to_db_record(execution: Dict[str, Any]) -> Dict[str, Any]:
        """Convert execution dict to DB-compatible record."""
        return {
            "id": execution.get("id"),
            "workflow_id": execution.get("workflow_id"),
            "workflow_version": execution.get("workflow_version", 1),
            "status": execution.get("status", "queued"),
            "trigger_type": execution.get("trigger_type", "manual"),
            "error": execution.get("error"),
            "metadata_json": json.dumps(execution.get("metadata", {})),
            "started_at": execution.get("started_at"),
            "completed_at": execution.get("completed_at"),
            "last_heartbeat": execution.get("last_heartbeat"),
        }

    @staticmethod
    def db_record_to_execution(record: Dict[str, Any]) -> Dict[str, Any]:
        """Convert DB record to execution dict."""
        return {
            "id": record.get("id"),
            "workflow_id": record.get("workflow_id"),
            "workflow_version": record.get("workflow_version", 1),
            "status": record.get("status"),
            "trigger_type": record.get("trigger_type"),
            "error": record.get("error"),
            "metadata": json.loads(record.get("metadata_json", "{}")),
            "started_at": record.get("started_at"),
            "completed_at": record.get("completed_at"),
            "last_heartbeat": record.get("last_heartbeat"),
        }

    @staticmethod
    def checkpoint_to_db_record(checkpoint: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": checkpoint.get("id"),
            "execution_id": checkpoint.get("execution_id"),
            "step_index": checkpoint.get("step_index", 0),
            "state_json": json.dumps(checkpoint.get("state", {})),
        }

    @staticmethod
    def db_record_to_checkpoint(record: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "id": record.get("id"),
            "execution_id": record.get("execution_id"),
            "step_index": record.get("step_index"),
            "state": json.loads(record.get("state_json", "{}")),
        }
