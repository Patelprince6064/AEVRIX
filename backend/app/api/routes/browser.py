"""API routes for the Browser Agent — controlled browser interaction."""
import json
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse

from backend.app.auth.middleware import get_current_user
from backend.app.browser.service import BrowserService
from backend.app.browser.state import BrowserAction
from backend.app.browser_use.schemas import BrowserUseApproveRequest, BrowserUseTaskRequest
from backend.app.browser_use.service import BrowserUseBusy, BrowserUseRejected, get_browser_use_service
from backend.app.browser_use.adapter import BrowserUseConfigError
from backend.app.schemas.browser import (
    BrowserActionRequest,
    BrowserActionResponse,
    BrowserApprovalActionRequest,
    BrowserClickRequest,
    BrowserDownloadRequest,
    BrowserNavigateRequest,
    BrowserObservationResponse,
    BrowserScreenshotRequest,
    BrowserScrollRequest,
    BrowserSelectRequest,
    BrowserSessionCreateRequest,
    BrowserSessionResponse,
    BrowserTypeRequest,
    BrowserWaitRequest,
)

router = APIRouter(prefix="/browser", tags=["browser"])

_service: Optional[BrowserService] = None


def _get_service() -> BrowserService:
    global _service
    if _service is None:
        _service = BrowserService.get_instance()
    return _service


def _sse(event_type: str, data: Dict[str, Any]) -> str:
    payload = {"type": event_type, **data}
    return f"data: {json.dumps(payload)}\n\n"


# ─── Session Management ──────────────────────────────────────────────────────

@router.post("/sessions", status_code=status.HTTP_201_CREATED,
             summary="Create a new browser session")
async def create_session(
    data: BrowserSessionCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    try:
        service = _get_service()
        session = await service.create_session(
            user_id=current_user["user_id"],
            metadata=data.metadata,
        )
        return session.to_dict()
    except Exception as e:
        from backend.app.core.logging import logger
        logger.warning("create_session failed: %s", e)
        raise HTTPException(status_code=500, detail="Failed to create browser session")


@router.get("/sessions", summary="List browser sessions")
async def list_sessions(current_user: dict = Depends(get_current_user)):
    try:
        service = _get_service()
        return service.list_sessions(user_id=current_user["user_id"])
    except Exception as e:
        from backend.app.core.logging import logger
        logger.warning("list_sessions failed: %s", e)
        raise HTTPException(status_code=500, detail="Failed to list browser sessions")


@router.get("/sessions/{session_id}", summary="Get session details")
async def get_session(session_id: str, current_user: dict = Depends(get_current_user)):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return session.to_dict()


@router.delete("/sessions/{session_id}", summary="Close browser session")
async def close_session(session_id: str, current_user: dict = Depends(get_current_user)):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    closed = await service.close_session(session_id)
    return {"closed": closed, "session_id": session_id}


# ─── Navigation ──────────────────────────────────────────────────────────────

@router.post("/sessions/{session_id}/navigate", summary="Navigate to URL")
async def navigate(
    session_id: str,
    data: BrowserNavigateRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    result = await service.navigate(session_id, data.url)
    return result


@router.post("/sessions/{session_id}/back", summary="Go back")
async def go_back(session_id: str, current_user: dict = Depends(get_current_user)):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.go_back(session_id)


@router.post("/sessions/{session_id}/forward", summary="Go forward")
async def go_forward(session_id: str, current_user: dict = Depends(get_current_user)):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.go_forward(session_id)


@router.post("/sessions/{session_id}/reload", summary="Reload page")
async def reload(session_id: str, current_user: dict = Depends(get_current_user)):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.reload(session_id)


# ─── Actions ─────────────────────────────────────────────────────────────────

@router.post("/sessions/{session_id}/click", summary="Click element")
async def click(
    session_id: str,
    data: BrowserClickRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.click(session_id, data.target, data.selector)


@router.post("/sessions/{session_id}/type", summary="Type text")
async def type_text(
    session_id: str,
    data: BrowserTypeRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.type_text(session_id, data.target, data.text, data.selector, data.clear)


@router.post("/sessions/{session_id}/select", summary="Select option")
async def select_option(
    session_id: str,
    data: BrowserSelectRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.select_option(session_id, data.target, data.value, data.selector)


@router.post("/sessions/{session_id}/scroll", summary="Scroll page")
async def scroll(
    session_id: str,
    data: BrowserScrollRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.scroll(session_id, data.direction, data.amount)


@router.post("/sessions/{session_id}/wait", summary="Wait for condition")
async def wait_for(
    session_id: str,
    data: BrowserWaitRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.wait_for(session_id, data.condition, data.timeout)


@router.post("/sessions/{session_id}/screenshot", summary="Take screenshot")
async def screenshot(
    session_id: str,
    data: BrowserScreenshotRequest = BrowserScreenshotRequest(),
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.screenshot(session_id, data.full_page)


@router.post("/sessions/{session_id}/download", summary="Download file")
async def download(
    session_id: str,
    data: BrowserDownloadRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return await service.download_file(session_id, data.url)


# ─── Generic Action ──────────────────────────────────────────────────────────

@router.post("/sessions/{session_id}/action", summary="Execute generic browser action")
async def execute_action(
    session_id: str,
    data: BrowserActionRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    params = data.parameters.copy()
    if data.selector:
        params["selector"] = data.selector
    action = BrowserAction(
        action_type=data.action_type,
        target=data.target,
        parameters=params,
    )
    return await service.execute_action(session_id, action)


# ─── Observation ─────────────────────────────────────────────────────────────

@router.post("/sessions/{session_id}/observe", summary="Observe current page")
async def observe(session_id: str, current_user: dict = Depends(get_current_user)):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    observations = await service.observe(session_id)
    return {"observations": observations, "count": len(observations)}


@router.get("/sessions/{session_id}/actions", summary="Get action history")
async def get_actions(session_id: str, current_user: dict = Depends(get_current_user)):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")
    return service.get_action_history(session_id)


# ─── Approval ────────────────────────────────────────────────────────────────

@router.get("/approvals/pending", summary="Get pending approvals")
async def get_pending_approvals(
    session_id: Optional[str] = Query(None),
    current_user: dict = Depends(get_current_user),
):
    try:
        service = _get_service()
        return service.approval.get_pending(session_id)
    except Exception as e:
        from backend.app.core.logging import logger
        logger.warning("get_pending_approvals failed: %s", e)
        raise HTTPException(status_code=500, detail="Failed to get pending approvals")


@router.post("/approvals/{request_id}", summary="Approve or reject")
async def handle_approval(
    request_id: str,
    data: BrowserApprovalActionRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    if data.action == "approve":
        result = service.approval.approve(request_id)
    else:
        result = service.approval.reject(request_id)
    if not result:
        raise HTTPException(status_code=404, detail="Approval request not found")
    return result.to_dict()


# ─── Goal Execution (SSE) ───────────────────────────────────────────────────

@router.post("/sessions/{session_id}/execute", summary="Execute goal (streaming)")
async def execute_goal(
    session_id: str,
    data: BrowserActionRequest,
    current_user: dict = Depends(get_current_user),
):
    service = _get_service()
    session = service.get_session(session_id)
    if not session or session.user_id != current_user["user_id"]:
        raise HTTPException(status_code=404, detail="Session not found")

    async def _event_stream():
        try:
            action = BrowserAction(
                action_type=data.action_type,
                target=data.target,
                parameters=data.parameters,
            )
            result = await service.execute_action(session_id, action)
            yield _sse("action_result", result)
        except Exception as e:
            yield _sse("error", {"message": str(e)})
        yield _sse("done", {})

    return StreamingResponse(_event_stream(), media_type="text/event-stream")


# ─── Autonomous Browser Use Tasks (Phase 24) ───────────────────────────────

@router.post("/use/tasks", status_code=status.HTTP_201_CREATED,
             summary="Submit an autonomous browser task")
@router.post("/tasks", status_code=status.HTTP_201_CREATED,
             summary="Submit an autonomous browser task (alias)")
async def create_browser_use_task(
    data: BrowserUseTaskRequest,
    current_user: dict = Depends(get_current_user),
):
    try:
        service = get_browser_use_service()
        return (await service.submit(current_user["user_id"], data)).model_dump()
    except BrowserUseRejected as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except BrowserUseBusy as exc:
        raise HTTPException(status_code=429, detail=str(exc))
    except BrowserUseConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        from backend.app.core.logging import logger
        logger.exception("create_browser_use_task failed")
        raise HTTPException(status_code=500, detail="Failed to create browser task")


@router.get("/use/tasks", summary="List recent browser tasks")
@router.get("/tasks", summary="List recent browser tasks (alias)")
async def list_browser_use_tasks(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user),
):
    service = get_browser_use_service()
    return [t.model_dump() for t in service.list(current_user["user_id"], limit, offset)]


@router.get("/use/tasks/{task_id}", summary="Get browser task status and result")
@router.get("/tasks/{task_id}", summary="Get browser task status and result (alias)")
async def get_browser_use_task(task_id: str, current_user: dict = Depends(get_current_user)):
    service = get_browser_use_service()
    result = service.get(task_id, current_user["user_id"])
    if result is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return result.model_dump()


@router.post("/use/tasks/{task_id}/cancel", summary="Cancel a browser task")
@router.post("/tasks/{task_id}/cancel", summary="Cancel a browser task (alias)")
async def cancel_browser_use_task(task_id: str, current_user: dict = Depends(get_current_user)):
    service = get_browser_use_service()
    result = await service.cancel(task_id, current_user["user_id"])
    if result is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return result.model_dump()


@router.post("/use/tasks/{task_id}/approve", summary="Approve or reject a pending action")
@router.post("/tasks/{task_id}/approve", summary="Approve or reject a pending action (alias)")
async def approve_browser_use_task(
    task_id: str,
    data: BrowserUseApproveRequest,
    current_user: dict = Depends(get_current_user),
):
    service = get_browser_use_service()
    result = await service.decide_approval(task_id, current_user["user_id"], data.decision, data.reason)
    if result is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return result.model_dump()

