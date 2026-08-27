"""API routes for computer-use sessions and actions."""
import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.computer_use.manager import ComputerUseManager
from backend.app.computer_use.state import ComputerAction
from backend.app.db.database import get_db
from backend.app.schemas.computer_use import (
    ComputerActionRequest,
    ComputerActionResponse,
    ComputerApprovalActionRequest,
    ComputerApprovalResponse,
    ComputerCheckpointResponse,
    ComputerGoalRequest,
    ComputerSessionCreateRequest,
    ComputerSessionResponse,
)

router = APIRouter(prefix="/computer", tags=["computer_use"])

_manager: Optional[ComputerUseManager] = None


def _get_manager() -> ComputerUseManager:
    global _manager
    if _manager is None:
        _manager = ComputerUseManager.get_instance()
    return _manager


def _sse(event_type: str, data: Dict[str, Any]) -> str:
    payload = {"type": event_type, **data}
    return f"data: {json.dumps(payload)}\n\n"


@router.post(
    "/sessions",
    status_code=status.HTTP_201_CREATED,
    summary="Create a new computer-use session",
)
async def create_session(data: ComputerSessionCreateRequest):
    manager = _get_manager()
    session = manager.create_session(
        user_id="default_user",
        task_id=data.task_id,
        workflow_id=data.workflow_id,
        allowed_domains=data.allowed_domains,
        blocked_domains=data.blocked_domains,
        requires_approval_for=data.requires_approval_for,
        dry_run=data.dry_run,
    )
    return session


@router.get("/sessions", summary="List computer-use sessions")
async def list_sessions(user_id: Optional[str] = Query(None)):
    manager = _get_manager()
    return manager.list_sessions(user_id)


@router.get("/sessions/{session_id}", summary="Get session details")
async def get_session(session_id: str):
    manager = _get_manager()
    session = manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return session


@router.post("/sessions/{session_id}/start", summary="Start a session")
async def start_session(session_id: str):
    manager = _get_manager()
    session = manager.start_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return session


@router.post("/sessions/{session_id}/pause", summary="Pause a session")
async def pause_session(session_id: str):
    manager = _get_manager()
    session = manager.pause_session(session_id)
    if not session:
        raise HTTPException(status_code=400, detail="Session cannot be paused")
    return session


@router.post("/sessions/{session_id}/resume", summary="Resume a session")
async def resume_session(session_id: str):
    manager = _get_manager()
    session = manager.resume_session(session_id)
    if not session:
        raise HTTPException(status_code=400, detail="Session cannot be resumed")
    return session


@router.post("/sessions/{session_id}/cancel", summary="Cancel a session")
async def cancel_session(session_id: str):
    manager = _get_manager()
    session = manager.cancel_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return session


@router.post("/sessions/{session_id}/terminate", summary="Terminate a session")
async def terminate_session(session_id: str):
    manager = _get_manager()
    session = manager.terminate_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return session


@router.get("/sessions/{session_id}/status", summary="Get session status")
async def get_session_status(session_id: str):
    manager = _get_manager()
    status_data = manager.get_session_status(session_id)
    if not status_data:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return status_data


@router.post("/sessions/{session_id}/actions", status_code=status.HTTP_200_OK,
             summary="Execute an action in a session")
async def execute_action(session_id: str, data: ComputerActionRequest):
    manager = _get_manager()
    session = manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    action = ComputerAction(
        action_type=data.action_type,
        target=data.target,
        parameters=data.parameters,
    )
    result = await manager.execute_action(session_id, action)
    return result


@router.get("/sessions/{session_id}/actions", summary="Get action history")
async def get_action_history(session_id: str):
    manager = _get_manager()
    session = manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return manager.get_action_history(session_id)


@router.get("/sessions/{session_id}/screenshots", summary="Get screenshots")
async def get_screenshots(session_id: str):
    manager = _get_manager()
    return manager.get_screenshots(session_id)


@router.post("/sessions/{session_id}/execute", status_code=status.HTTP_200_OK,
             summary="Execute a goal in a session (streaming)")
async def execute_goal(session_id: str, data: ComputerGoalRequest):
    manager = _get_manager()
    session = manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")

    async def _event_stream():
        try:
            async for event in manager.execute_goal(session_id, data.goal, data.context):
                yield _sse(event.get("type", "unknown"), event)
        except Exception as e:
            yield _sse("error", {"message": str(e)})
        yield _sse("done", {})

    return StreamingResponse(_event_stream(), media_type="text/event-stream")


@router.get("/sessions/{session_id}/checkpoint", summary="Get session checkpoint")
async def get_checkpoint(session_id: str):
    manager = _get_manager()
    checkpoint = manager.create_checkpoint(session_id)
    if not checkpoint:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return checkpoint


@router.post("/sessions/{session_id}/checkpoint/restore", summary="Restore from checkpoint")
async def restore_checkpoint(session_id: str):
    manager = _get_manager()
    checkpoint = manager.create_checkpoint(session_id)
    if not checkpoint:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    restored = manager.restore_checkpoint(checkpoint)
    return restored if restored else {"error": "Failed to restore checkpoint"}


@router.get("/sessions/{session_id}/verification", summary="Get verification summary")
async def get_verification(session_id: str):
    manager = _get_manager()
    return manager.get_verification_summary(session_id)


@router.get("/sessions/{session_id}/recovery", summary="Get recovery history")
async def get_recovery(session_id: str):
    manager = _get_manager()
    return manager.get_recovery_history(session_id)
