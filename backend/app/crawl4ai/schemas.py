"""Pydantic schemas for Crawl4AI Web Research and Content Ingestion."""
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class CrawlMode(str, Enum):
    SINGLE = "single"          # Single-page extraction
    CRAWL = "crawl"            # Bounded multi-page crawl
    RESEARCH = "research"      # Research synthesis with evidence extraction
    STRUCTURED = "structured"  # Structured metadata / table extraction


class ResearchTaskStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


TERMINAL_RESEARCH_STATUSES = {
    ResearchTaskStatus.COMPLETED,
    ResearchTaskStatus.FAILED,
    ResearchTaskStatus.CANCELLED,
}


class ResearchEvidence(BaseModel):
    """Grounded evidence excerpt linking claim directly to source URL."""
    claim: str = Field(..., description="Factual claim or insight")
    source_url: str = Field(..., description="Canonical source URL where claim was found")
    page_title: str = Field(default="", description="Title of the source webpage")
    evidence_excerpt: str = Field(default="", description="Verbatim or close passage supporting claim")
    confidence: str = Field(default="supported", description="'supported' | 'partial' | 'inferred'")


class ResearchPageResult(BaseModel):
    """Normalized output from crawling an individual webpage."""
    url: str
    canonical_url: Optional[str] = None
    title: str = ""
    markdown: str = ""
    content_hash: str = ""
    status_code: Optional[int] = None
    success: bool = True
    error: Optional[str] = None
    depth: int = 0
    tables: List[Dict[str, Any]] = Field(default_factory=list)
    links: List[str] = Field(default_factory=list)


class ResearchTaskRequest(BaseModel):
    """Validated input for an autonomous web research task."""
    query: str = Field(
        ...,
        min_length=3,
        max_length=2000,
        description="Research topic, question, or technology to research",
    )
    start_urls: List[str] = Field(
        ...,
        min_length=1,
        max_length=10,
        description="Starting URLs to research (must be public http/https)",
    )
    mode: CrawlMode = Field(
        default=CrawlMode.CRAWL,
        description="Crawling mode: single, crawl, research, or structured",
    )
    max_pages: int = Field(
        default=5,
        ge=1,
        le=15,
        description="Maximum pages to crawl (hard ceiling 15)",
    )
    max_depth: int = Field(
        default=2,
        ge=1,
        le=3,
        description="Maximum crawl link depth (hard ceiling 3)",
    )
    output_format: str = Field(
        default="markdown",
        description="Output format ('markdown', 'text', 'json')",
    )
    ingest_into_rag: bool = Field(
        default=False,
        description="Whether to ingest successful crawled pages into permanent RAG vector store",
    )
    allowed_domains: Optional[List[str]] = Field(
        default=None,
        description="Optional list of authorized domains to constrain crawl",
    )

    @field_validator("query")
    @classmethod
    def _strip_query(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 3:
            raise ValueError("Query must be at least 3 characters")
        return cleaned

    @field_validator("start_urls")
    @classmethod
    def _clean_urls(cls, urls: List[str]) -> List[str]:
        cleaned = []
        for u in urls:
            u_clean = u.strip()
            if u_clean:
                if not (u_clean.startswith("http://") or u_clean.startswith("https://")):
                    raise ValueError(f"URL must start with http:// or https://: {u_clean}")
                cleaned.append(u_clean)
        if not cleaned:
            raise ValueError("At least one valid URL is required")
        return cleaned


class ResearchIngestRequest(BaseModel):
    """Request to ingest existing crawled pages into AEVRIX RAG."""
    page_urls: Optional[List[str]] = Field(
        default=None,
        description="Specific crawled page URLs to ingest (if omitted, all successful pages)",
    )


class ResearchTaskResponse(BaseModel):
    """Structured response for a web research task."""
    task_id: str
    status: ResearchTaskStatus
    query: str
    mode: CrawlMode = CrawlMode.CRAWL
    summary: str = ""
    evidence: List[ResearchEvidence] = Field(default_factory=list)
    pages: List[ResearchPageResult] = Field(default_factory=list)
    pages_count: int = 0
    ingested: bool = False
    ingested_document_id: Optional[str] = None
    error: Optional[str] = None
    created_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class ResearchError(BaseModel):
    """Sanitized error response without secrets or stack traces."""
    code: str
    message: str
    task_id: Optional[str] = None
    retryable: bool = False
