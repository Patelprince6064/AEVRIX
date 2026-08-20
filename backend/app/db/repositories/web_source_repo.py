"""Repository for Web Sources, Cached Pages, and Citations persistence."""
import hashlib
import json
import logging
from typing import Any, Dict, List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models import CitationDB, WebPageDB, WebSourceDB

logger = logging.getLogger("nova.db.repositories.web_source")


class WebSourceRepository:
    """Repository handling persistence of discovered web sources, page contents, and citations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_source(
        self,
        agent_task_id: str,
        url: str,
        title: str = "",
        domain: str = "",
        source_type: str = "webpage",
        meta_info: Optional[Dict[str, Any]] = None,
    ) -> WebSourceDB:
        """Persist a new web source record."""
        source = WebSourceDB(
            agent_task_id=agent_task_id,
            url=url,
            title=title,
            domain=domain,
            source_type=source_type,
            meta_info=json.dumps(meta_info or {}),
        )
        self.session.add(source)
        await self.session.commit()
        await self.session.refresh(source)
        return source

    async def get_or_create_source(
        self,
        agent_task_id: str,
        url: str,
        title: str = "",
        domain: str = "",
        source_type: str = "webpage",
        meta_info: Optional[Dict[str, Any]] = None,
    ) -> WebSourceDB:
        """Get existing source for task or create a new one."""
        stmt = select(WebSourceDB).where(
            WebSourceDB.agent_task_id == agent_task_id,
            WebSourceDB.url == url,
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()
        if existing:
            return existing

        return await self.create_source(
            agent_task_id=agent_task_id,
            url=url,
            title=title,
            domain=domain,
            source_type=source_type,
            meta_info=meta_info,
        )

    async def store_page_content(
        self,
        source_id: str,
        content: str,
    ) -> WebPageDB:
        """Store clean page content with SHA256 hash deduplication."""
        content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

        stmt = select(WebPageDB).where(
            WebPageDB.source_id == source_id,
            WebPageDB.content_hash == content_hash,
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()
        if existing:
            return existing

        page = WebPageDB(
            source_id=source_id,
            content_hash=content_hash,
            content=content,
        )
        self.session.add(page)
        await self.session.commit()
        await self.session.refresh(page)
        return page

    async def create_citation(
        self,
        agent_task_id: str,
        source_id: str,
        reference_label: str = "[1]",
        message_id: Optional[str] = None,
    ) -> CitationDB:
        """Record a verified citation."""
        citation = CitationDB(
            agent_task_id=agent_task_id,
            source_id=source_id,
            reference_label=reference_label,
            message_id=message_id,
        )
        self.session.add(citation)
        await self.session.commit()
        await self.session.refresh(citation)
        return citation

    async def list_sources_by_task(self, agent_task_id: str) -> List[WebSourceDB]:
        """Retrieve all sources linked to a task."""
        stmt = (
            select(WebSourceDB)
            .where(WebSourceDB.agent_task_id == agent_task_id)
            .order_by(WebSourceDB.retrieved_at)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_citations_by_task(self, agent_task_id: str) -> List[CitationDB]:
        """Retrieve all citations linked to a task."""
        stmt = (
            select(CitationDB)
            .where(CitationDB.agent_task_id == agent_task_id)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
