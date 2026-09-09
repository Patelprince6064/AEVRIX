"""Checkpointing system for mission recovery."""
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import MissionCheckpointDB, MissionDB, MissionTaskDB

logger = logging.getLogger("nova.mission.checkpoint")


class CheckpointManager:
    """Manages mission checkpoints for crash recovery."""

    async def save_checkpoint(
        self,
        db: AsyncSession,
        mission: MissionDB,
        tasks: List[MissionTaskDB],
        observations: Optional[List[Dict[str, Any]]] = None,
    ) -> MissionCheckpointDB:
        completed = [t.id for t in tasks if t.status == "completed"]
        pending = [t.id for t in tasks if t.status in ("pending", "ready", "running")]
        results = {}
        for t in tasks:
            if t.result_json and t.result_json != "{}":
                try:
                    results[t.id] = json.loads(t.result_json)
                except (json.JSONDecodeError, TypeError):
                    results[t.id] = {}

        checkpoint = MissionCheckpointDB(
            mission_id=mission.id,
            checkpoint_number=(mission.current_step or 0) + 1,
            plan_version=mission.plan_version,
            current_step=mission.current_step or 0,
            mission_status=mission.status,
            completed_tasks_json=json.dumps(completed),
            pending_tasks_json=json.dumps(pending),
            task_results_json=json.dumps(results),
            observations_json=json.dumps(observations or []),
            plan_json=mission.plan_json or "{}",
            metadata_json=json.dumps({
                "total_tool_calls": mission.total_tool_calls,
                "total_model_calls": mission.total_model_calls,
                "replan_count": mission.replan_count,
            }),
        )
        db.add(checkpoint)
        await db.flush()
        logger.info("Checkpoint %d saved for mission %s", checkpoint.checkpoint_number, mission.id)
        return checkpoint

    async def get_latest_checkpoint(
        self, db: AsyncSession, mission_id: str
    ) -> Optional[MissionCheckpointDB]:
        query = (
            select(MissionCheckpointDB)
            .where(MissionCheckpointDB.mission_id == mission_id)
            .order_by(MissionCheckpointDB.checkpoint_number.desc())
            .limit(1)
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def get_checkpoint(
        self, db: AsyncSession, mission_id: str, checkpoint_number: int
    ) -> Optional[MissionCheckpointDB]:
        query = select(MissionCheckpointDB).where(
            MissionCheckpointDB.mission_id == mission_id,
            MissionCheckpointDB.checkpoint_number == checkpoint_number,
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()

    async def restore_from_checkpoint(
        self, db: AsyncSession, checkpoint: MissionCheckpointDB
    ) -> Dict[str, Any]:
        return {
            "checkpoint_number": checkpoint.checkpoint_number,
            "plan_version": checkpoint.plan_version,
            "current_step": checkpoint.current_step,
            "mission_status": checkpoint.mission_status,
            "completed_tasks": json.loads(checkpoint.completed_tasks_json or "[]"),
            "pending_tasks": json.loads(checkpoint.pending_tasks_json or "[]"),
            "task_results": json.loads(checkpoint.task_results_json or "{}"),
            "observations": json.loads(checkpoint.observations_json or "[]"),
            "plan": json.loads(checkpoint.plan_json or "{}"),
            "metadata": json.loads(checkpoint.metadata_json or "{}"),
        }

    async def list_checkpoints(
        self, db: AsyncSession, mission_id: str
    ) -> List[MissionCheckpointDB]:
        query = (
            select(MissionCheckpointDB)
            .where(MissionCheckpointDB.mission_id == mission_id)
            .order_by(MissionCheckpointDB.checkpoint_number)
        )
        result = await db.execute(query)
        return list(result.scalars().all())
