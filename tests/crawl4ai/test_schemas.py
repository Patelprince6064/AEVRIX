"""Unit tests for Crawl4AI request/response Pydantic schemas."""
import pytest
from pydantic import ValidationError

from backend.app.crawl4ai.schemas import (
    CrawlMode,
    ResearchEvidence,
    ResearchPageResult,
    ResearchTaskRequest,
    ResearchTaskResponse,
    ResearchTaskStatus,
)


def test_valid_request():
    req = ResearchTaskRequest(
        query="FastAPI tutorial documentation",
        start_urls=["https://fastapi.tiangolo.com/"],
        mode=CrawlMode.CRAWL,
        max_pages=5,
        max_depth=2,
    )
    assert req.query == "FastAPI tutorial documentation"
    assert req.start_urls == ["https://fastapi.tiangolo.com/"]
    assert req.max_pages == 5
    assert req.max_depth == 2
    assert req.ingest_into_rag is False


def test_invalid_query_rejected():
    with pytest.raises(ValidationError):
        ResearchTaskRequest(query="a", start_urls=["https://example.com"])

    with pytest.raises(ValidationError):
        ResearchTaskRequest(query="   ", start_urls=["https://example.com"])


def test_invalid_urls_rejected():
    with pytest.raises(ValidationError):
        ResearchTaskRequest(query="valid query", start_urls=[])

    with pytest.raises(ValidationError):
        ResearchTaskRequest(query="valid query", start_urls=["ftp://example.com"])

    with pytest.raises(ValidationError):
        ResearchTaskRequest(query="valid query", start_urls=["file:///etc/passwd"])


def test_bounds_on_pages_and_depth():
    with pytest.raises(ValidationError):
        ResearchTaskRequest(query="valid query", start_urls=["https://example.com"], max_pages=0)

    with pytest.raises(ValidationError):
        ResearchTaskRequest(query="valid query", start_urls=["https://example.com"], max_pages=50)

    with pytest.raises(ValidationError):
        ResearchTaskRequest(query="valid query", start_urls=["https://example.com"], max_depth=5)


def test_evidence_model():
    ev = ResearchEvidence(
        claim="FastAPI supports async endpoints natively.",
        source_url="https://fastapi.tiangolo.com/async/",
        page_title="Concurrency and async / await",
        evidence_excerpt="You can define path operations with async def...",
        confidence="supported",
    )
    assert ev.confidence == "supported"
    assert ev.source_url == "https://fastapi.tiangolo.com/async/"


def test_page_result_model():
    res = ResearchPageResult(
        url="https://example.com",
        title="Example Domain",
        markdown="# Example Domain\n\nThis domain is for use in examples.",
        content_hash="abc123hash",
        success=True,
    )
    assert res.success is True
    assert res.title == "Example Domain"
    assert res.depth == 0
