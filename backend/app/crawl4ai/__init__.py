"""Crawl4AI web research and content ingestion package."""
from backend.app.crawl4ai.adapter import Crawl4AIAdapter, Crawl4AIConfigError
from backend.app.crawl4ai.schemas import (
    CrawlMode,
    ResearchEvidence,
    ResearchIngestRequest,
    ResearchPageResult,
    ResearchTaskRequest,
    ResearchTaskResponse,
    ResearchTaskStatus,
)
from backend.app.crawl4ai.security import CrawlSecurity
from backend.app.crawl4ai.service import (
    WebResearchBusy,
    WebResearchTaskService,
    get_web_research_service,
)

__all__ = [
    "Crawl4AIAdapter",
    "Crawl4AIConfigError",
    "CrawlMode",
    "ResearchEvidence",
    "ResearchIngestRequest",
    "ResearchPageResult",
    "ResearchTaskRequest",
    "ResearchTaskResponse",
    "ResearchTaskStatus",
    "CrawlSecurity",
    "WebResearchBusy",
    "WebResearchTaskService",
    "get_web_research_service",
]
