"""Web Research & Knowledge Ingestion Task Service.

Lifecycle: queued -> running -> completed | failed | cancelled

Responsibilities:
- Coordinates Crawl4AI web research runs under a concurrency semaphore.
- Synthesizes research findings into grounded evidence and summaries.
- Provides optional ingestion of crawled content into AEVRIX's RAG knowledge store.
- Persists research task state and page metadata in WebResearchTaskDB.
- Enforces strict multi-tenant authorization (scoped to current_user["user_id"]).
"""
import asyncio
import json
import os
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.app.core.config import get_settings
from backend.app.core.logging import logger
from backend.app.crawl4ai.adapter import Crawl4AIAdapter, Crawl4AIConfigError
from backend.app.crawl4ai.schemas import (
    CrawlMode,
    ResearchEvidence,
    ResearchPageResult,
    ResearchTaskRequest,
    ResearchTaskResponse,
    ResearchTaskStatus,
    TERMINAL_RESEARCH_STATUSES,
)


def _utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


@dataclass
class _TaskRecord:
    task_id: str
    user_id: str
    query: str
    start_urls: List[str]
    mode: CrawlMode
    max_pages: int
    max_depth: int
    ingest_into_rag: bool
    allowed_domains: Optional[List[str]]
    status: ResearchTaskStatus = ResearchTaskStatus.QUEUED
    summary: str = ""
    evidence: List[ResearchEvidence] = field(default_factory=list)
    pages: List[ResearchPageResult] = field(default_factory=list)
    ingested: bool = False
    ingested_document_id: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=_utcnow)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    handle: Optional[asyncio.Task] = None


class WebResearchBusy(RuntimeError):
    """Raised when research concurrency limit is reached (HTTP 429)."""


class WebResearchTaskService:
    """Singleton service for executing web research and knowledge ingestion."""

    _instance: Optional["WebResearchTaskService"] = None

    def __init__(self) -> None:
        self._tasks: Dict[str, _TaskRecord] = {}
        self._lock = asyncio.Lock()
        self._semaphore: Optional[asyncio.Semaphore] = None
        self._adapter: Optional[Crawl4AIAdapter] = None

    @classmethod
    def get_instance(cls) -> "WebResearchTaskService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _get_semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            settings = get_settings()
            limit = max(1, int(getattr(settings, "CRAWL_MAX_CONCURRENT_TASKS", 3)))
            self._semaphore = asyncio.Semaphore(limit)
        return self._semaphore

    def _get_adapter(self) -> Crawl4AIAdapter:
        if self._adapter is None:
            self._adapter = Crawl4AIAdapter()
        return self._adapter

    # ─── Task Submission ─────────────────────────────────────────────────────

    async def submit(self, user_id: str, request: ResearchTaskRequest) -> ResearchTaskResponse:
        settings = get_settings()
        if not getattr(settings, "CRAWL4AI_ENABLED", True):
            raise Crawl4AIConfigError("Web research is disabled (CRAWL4AI_ENABLED=false)")

        task_id = str(uuid.uuid4())
        rec = _TaskRecord(
            task_id=task_id,
            user_id=user_id,
            query=request.query,
            start_urls=request.start_urls,
            mode=request.mode,
            max_pages=request.max_pages,
            max_depth=request.max_depth,
            ingest_into_rag=request.ingest_into_rag,
            allowed_domains=request.allowed_domains,
        )

        async with self._lock:
            self._tasks[task_id] = rec

        await self._persist_db(rec)

        # Launch execution in background task
        loop = asyncio.get_running_loop()
        handle = loop.create_task(self._execute_task(task_id))
        rec.handle = handle

        return self._to_response(rec)

    # ─── Task Execution ──────────────────────────────────────────────────────

    async def _execute_task(self, task_id: str) -> None:
        rec = self._tasks.get(task_id)
        if not rec:
            return

        sem = self._get_semaphore()
        if sem.locked():
            logger.info(f"[WebResearchService] Task {task_id} waiting for crawler capacity")

        try:
            async with sem:
                rec.status = ResearchTaskStatus.RUNNING
                rec.started_at = _utcnow()
                await self._persist_db(rec)

                adapter = self._get_adapter()
                settings = get_settings()
                timeout = float(getattr(settings, "CRAWL_TASK_TIMEOUT_SECONDS", 180.0))

                pages = await adapter.crawl_bounded(
                    start_urls=rec.start_urls,
                    max_pages=rec.max_pages,
                    max_depth=rec.max_depth,
                    mode=rec.mode,
                    timeout_seconds=timeout,
                    allowed_domains=rec.allowed_domains,
                )
                rec.pages = pages

                # Synthesize evidence and summary
                rec.evidence = self._extract_evidence(rec.query, pages)
                rec.summary = self._synthesize_summary(rec.query, pages, rec.evidence)

                # Optional automatic RAG ingestion
                if rec.ingest_into_rag and any(p.success for p in pages):
                    try:
                        doc_id = await self._ingest_pages_into_rag(rec.user_id, rec.query, pages)
                        rec.ingested = True
                        rec.ingested_document_id = doc_id
                    except Exception as exc:
                        logger.warning(f"[WebResearchService] RAG ingestion failed for task {task_id}: {exc}")

                rec.status = ResearchTaskStatus.COMPLETED
                rec.completed_at = _utcnow()

        except asyncio.CancelledError:
            rec.status = ResearchTaskStatus.CANCELLED
            rec.error = "Research task was cancelled by user"
            rec.completed_at = _utcnow()
            raise
        except Exception as exc:
            logger.exception(f"[WebResearchService] Task {task_id} failed: {exc}")
            rec.status = ResearchTaskStatus.FAILED
            rec.error = str(exc)
            rec.completed_at = _utcnow()
        finally:
            rec.handle = None
            await self._persist_db(rec)

    # ─── Evidence & Synthesis ────────────────────────────────────────────────

    def _extract_evidence(self, query: str, pages: List[ResearchPageResult]) -> List[ResearchEvidence]:
        """Extract grounded evidence passages linked to source URLs."""
        evidence: List[ResearchEvidence] = []
        keywords = [w.lower() for w in re.findall(r"\b\w{4,}\b", query)]

        for p in pages:
            if not p.success or not p.markdown:
                continue

            lines = p.markdown.split("\n")
            matched_blocks: List[str] = []
            for block in lines:
                block_clean = block.strip()
                if len(block_clean) < 30 or block_clean.startswith("#"):
                    continue
                block_lower = block_clean.lower()
                matches = sum(1 for kw in keywords if kw in block_lower)
                if matches > 0:
                    matched_blocks.append((matches, block_clean))

            matched_blocks.sort(key=lambda x: x[0], reverse=True)
            for _, text in matched_blocks[:2]:
                evidence.append(
                    ResearchEvidence(
                        claim=text[:160] + ("..." if len(text) > 160 else ""),
                        source_url=p.canonical_url or p.url,
                        page_title=p.title or p.url,
                        evidence_excerpt=text[:400],
                        confidence="supported",
                    )
                )

        return evidence[:8]

    def _synthesize_summary(
        self,
        query: str,
        pages: List[ResearchPageResult],
        evidence: List[ResearchEvidence],
    ) -> str:
        """Produce a clean research summary referencing source URLs."""
        successful_pages = [p for p in pages if p.success]
        if not successful_pages:
            return f"No pages could be extracted for query '{query}'."

        parts = [f"### Research Findings for: {query}\n"]
        parts.append(f"Successfully researched {len(successful_pages)} pages.\n")

        if evidence:
            parts.append("#### Key Insights & Grounded Evidence:")
            for ev in evidence:
                parts.append(f"- **{ev.page_title}** ([Source]({ev.source_url})): {ev.evidence_excerpt}")
            parts.append("")

        parts.append("#### Researched Sources:")
        for p in successful_pages:
            parts.append(f"- [{p.title or p.url}]({p.canonical_url or p.url})")

        return "\n".join(parts)

    # ─── RAG Ingestion Bridge ────────────────────────────────────────────────

    async def _ingest_pages_into_rag(
        self,
        user_id: str,
        query: str,
        pages: List[ResearchPageResult],
    ) -> str:
        """Ingest successful crawled pages into the existing AEVRIX RAG vector database."""
        from backend.app.db.database import AsyncSessionLocal
        from backend.app.db.repositories.file_repo import FileRepository
        from backend.app.files.storage import StorageManager
        from backend.app.memory.factory import create_embedding_provider
        from backend.app.memory.knowledge import KnowledgeIndexer

        settings = get_settings()
        storage = StorageManager(base_storage_path=settings.STORAGE_PATH)

        # Build consolidated research markdown document
        doc_lines = [f"# Web Research: {query}\n\n"]
        for p in pages:
            if p.success and p.markdown:
                doc_lines.append(f"## {p.title or p.url}\n")
                doc_lines.append(f"Source URL: {p.canonical_url or p.url}\n\n")
                doc_lines.append(p.markdown)
                doc_lines.append("\n\n---\n\n")

        full_content = "\n".join(doc_lines)
        content_bytes = full_content.encode("utf-8")
        safe_query = re.sub(r"[^a-zA-Z0-9_\-]+", "_", query)[:40]
        filename = f"research_{safe_query}.md"

        stored_filename, abs_path, sha256_hash, size_bytes = await storage.save_uploaded_bytes(
            content_bytes=content_bytes,
            original_filename=filename,
            file_type="md",
        )

        async with AsyncSessionLocal() as session:
            file_repo = FileRepository(session)
            file_db = await file_repo.create_file(
                original_filename=filename,
                stored_filename=stored_filename,
                mime_type="text/markdown",
                file_type="web_research",
                size_bytes=size_bytes,
                sha256=sha256_hash,
                storage_path=abs_path,
                user_id=user_id,
                meta_info={
                    "source": "web_research",
                    "query": query,
                    "pages_count": len([p for p in pages if p.success]),
                    "urls": [p.canonical_url or p.url for p in pages if p.success],
                },
            )

            # Chunk and embed via KnowledgeIndexer
            embedder = create_embedding_provider(settings)
            indexer = KnowledgeIndexer(
                session=session,
                embedder=embedder,
                chunk_size=settings.DOCUMENT_CHUNK_SIZE,
                chunk_overlap=settings.DOCUMENT_CHUNK_OVERLAP,
            )

            chunk_count = await indexer.index_file(
                file_id=file_db.id,
                content=full_content,
                filename=filename,
            )

            # Update file metadata to indexed
            meta_info = {
                "source": "web_research",
                "query": query,
                "indexed": True,
                "chunk_count": chunk_count,
            }
            file_db.meta_info = json.dumps(meta_info)
            await session.commit()

            logger.info(
                f"[WebResearchService] Ingested research into RAG: file_id={file_db.id}, chunks={chunk_count}"
            )
            return file_db.id

    # ─── Public Queries & Actions ────────────────────────────────────────────

    def get(self, task_id: str, user_id: str) -> Optional[ResearchTaskResponse]:
        rec = self._tasks.get(task_id)
        if rec and rec.user_id == user_id:
            return self._to_response(rec)
        return None

    def list(self, user_id: str, limit: int = 20, offset: int = 0) -> List[ResearchTaskResponse]:
        user_tasks = [t for t in self._tasks.values() if t.user_id == user_id]
        user_tasks.sort(key=lambda t: t.created_at, reverse=True)
        return [self._to_response(t) for t in user_tasks[offset : offset + limit]]

    def get_pages(self, task_id: str, user_id: str) -> Optional[List[ResearchPageResult]]:
        rec = self._tasks.get(task_id)
        if rec and rec.user_id == user_id:
            return rec.pages
        return None

    async def cancel(self, task_id: str, user_id: str) -> Optional[ResearchTaskResponse]:
        rec = self._tasks.get(task_id)
        if not rec or rec.user_id != user_id:
            return None

        if rec.status in TERMINAL_RESEARCH_STATUSES:
            return self._to_response(rec)

        if rec.handle and not rec.handle.done():
            rec.handle.cancel()

        rec.status = ResearchTaskStatus.CANCELLED
        rec.completed_at = _utcnow()
        rec.error = "Cancelled by user request"
        await self._persist_db(rec)
        return self._to_response(rec)

    async def ingest_task(
        self,
        task_id: str,
        user_id: str,
        page_urls: Optional[List[str]] = None,
    ) -> Optional[ResearchTaskResponse]:
        """Manually trigger RAG ingestion for a completed research task."""
        rec = self._tasks.get(task_id)
        if not rec or rec.user_id != user_id:
            return None

        if rec.status != ResearchTaskStatus.COMPLETED:
            raise ValueError(f"Task is not completed (current status: {rec.status})")

        pages_to_ingest = rec.pages
        if page_urls:
            url_set = set(page_urls)
            pages_to_ingest = [p for p in rec.pages if p.url in url_set or p.canonical_url in url_set]

        if not pages_to_ingest:
            raise ValueError("No pages available for ingestion")

        doc_id = await self._ingest_pages_into_rag(user_id, rec.query, pages_to_ingest)
        rec.ingested = True
        rec.ingested_document_id = doc_id
        await self._persist_db(rec)
        return self._to_response(rec)

    # ─── Helpers ─────────────────────────────────────────────────────────────

    def _to_response(self, rec: _TaskRecord) -> ResearchTaskResponse:
        return ResearchTaskResponse(
            task_id=rec.task_id,
            status=rec.status,
            query=rec.query,
            mode=rec.mode,
            summary=rec.summary,
            evidence=rec.evidence,
            pages=rec.pages,
            pages_count=len(rec.pages),
            ingested=rec.ingested,
            ingested_document_id=rec.ingested_document_id,
            error=rec.error,
            created_at=rec.created_at,
            started_at=rec.started_at,
            completed_at=rec.completed_at,
        )

    async def _persist_db(self, rec: _TaskRecord) -> None:
        try:
            from backend.app.db.database import AsyncSessionLocal
            from backend.app.db.models import WebResearchTaskDB
            from sqlalchemy import select

            async with AsyncSessionLocal() as session:
                stmt = select(WebResearchTaskDB).where(WebResearchTaskDB.id == rec.task_id)
                res = await session.execute(stmt)
                db_task = res.scalar_one_or_none()

                pages_json = json.dumps([p.model_dump() for p in rec.pages])
                evidence_json = json.dumps([e.model_dump() for e in rec.evidence])

                if db_task is None:
                    db_task = WebResearchTaskDB(
                        id=rec.task_id,
                        user_id=rec.user_id,
                        query=rec.query,
                        start_urls_json=json.dumps(rec.start_urls),
                        mode=rec.mode.value if hasattr(rec.mode, "value") else str(rec.mode),
                        max_pages=rec.max_pages,
                        max_depth=rec.max_depth,
                        status=rec.status.value if hasattr(rec.status, "value") else str(rec.status),
                        summary=rec.summary,
                        evidence_json=evidence_json,
                        pages_count=len(rec.pages),
                        ingested=rec.ingested,
                        ingested_document_id=rec.ingested_document_id,
                        result_json=pages_json,
                        error=rec.error,
                        created_at=rec.created_at,
                        started_at=rec.started_at,
                        completed_at=rec.completed_at,
                    )
                    session.add(db_task)
                else:
                    db_task.status = rec.status.value if hasattr(rec.status, "value") else str(rec.status)
                    db_task.summary = rec.summary
                    db_task.evidence_json = evidence_json
                    db_task.pages_count = len(rec.pages)
                    db_task.ingested = rec.ingested
                    db_task.ingested_document_id = rec.ingested_document_id
                    db_task.result_json = pages_json
                    db_task.error = rec.error
                    db_task.started_at = rec.started_at
                    db_task.completed_at = rec.completed_at

                await session.commit()
        except Exception as exc:
            logger.debug(f"[WebResearchService] DB persist skipped/failed: {exc}")


def get_web_research_service() -> WebResearchTaskService:
    return WebResearchTaskService.get_instance()
