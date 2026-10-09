"""API routes for Crawl4AI Web Research & Knowledge Ingestion (Phase 25)."""
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from backend.app.auth.middleware import get_current_user
from backend.app.crawl4ai.adapter import Crawl4AIConfigError
from backend.app.crawl4ai.schemas import (
    ResearchIngestRequest,
    ResearchPageResult,
    ResearchTaskRequest,
    ResearchTaskResponse,
)
from backend.app.crawl4ai.service import (
    WebResearchBusy,
    get_web_research_service,
)

logger = logging.getLogger("nova.api.research")
router = APIRouter(prefix="/research", tags=["Web Research & Crawling"])


@router.post(
    "/tasks",
    status_code=status.HTTP_201_CREATED,
    response_model=ResearchTaskResponse,
    summary="Submit an autonomous web research & crawl task",
)
async def create_research_task(
    data: ResearchTaskRequest,
    current_user: dict = Depends(get_current_user),
):
    """Start an asynchronous web research crawl across starting URLs."""
    try:
        service = get_web_research_service()
        return await service.submit(current_user["user_id"], data)
    except WebResearchBusy as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc))
    except Crawl4AIConfigError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("Failed to submit research task")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to start research task")


@router.get(
    "/tasks",
    response_model=List[ResearchTaskResponse],
    summary="List recent research tasks",
)
async def list_research_tasks(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_user),
):
    """List recent research tasks belonging to the authenticated user."""
    service = get_web_research_service()
    return service.list(current_user["user_id"], limit=limit, offset=offset)


@router.get(
    "/tasks/{task_id}",
    response_model=ResearchTaskResponse,
    summary="Get research task status, findings, and evidence",
)
async def get_research_task(
    task_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Fetch task status, findings, evidence excerpts, and page summaries."""
    service = get_web_research_service()
    task = service.get(task_id, current_user["user_id"])
    if task is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research task not found")
    return task


@router.get(
    "/tasks/{task_id}/pages",
    response_model=List[ResearchPageResult],
    summary="Get page-level crawl results and content previews",
)
async def get_research_task_pages(
    task_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Fetch page-by-page crawl details, normalized markdown, and extraction metadata."""
    service = get_web_research_service()
    pages = service.get_pages(task_id, current_user["user_id"])
    if pages is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research task not found")
    return pages


@router.post(
    "/tasks/{task_id}/ingest",
    response_model=ResearchTaskResponse,
    summary="Ingest crawled research pages into RAG knowledge vector store",
)
async def ingest_research_task(
    task_id: str,
    data: Optional[ResearchIngestRequest] = None,
    current_user: dict = Depends(get_current_user),
):
    """Ingest crawled content into AEVRIX persistent RAG vector store for semantic querying."""
    service = get_web_research_service()
    try:
        page_urls = data.page_urls if data else None
        res = await service.ingest_task(task_id, current_user["user_id"], page_urls=page_urls)
        if res is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research task not found")
        return res
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("Failed to ingest research into RAG")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to ingest research into RAG")


@router.post(
    "/tasks/{task_id}/cancel",
    response_model=ResearchTaskResponse,
    summary="Cancel a running research task",
)
async def cancel_research_task(
    task_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Cancel an active web research task."""
    service = get_web_research_service()
    res = await service.cancel(task_id, current_user["user_id"])
    if res is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Research task not found")
    return res
