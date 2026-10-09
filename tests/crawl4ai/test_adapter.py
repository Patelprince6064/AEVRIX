"""Unit tests for Crawl4AIAdapter with mocked Crawler."""
from unittest.mock import AsyncMock, MagicMock
import pytest

from backend.app.crawl4ai.adapter import Crawl4AIAdapter
from backend.app.crawl4ai.schemas import CrawlMode, ResearchPageResult
from backend.app.crawl4ai.security import CrawlSecurity


class FakeCrawlResult:
    def __init__(self, url="https://example.com", markdown="# Page Title\n\nContent", success=True, links=None, status_code=200):
        self.url = url
        self.redirected_url = url
        self.markdown = markdown
        self.cleaned_html = "<p>Content</p>"
        self.success = success
        self.status_code = status_code
        self.error_message = None if success else "Failed to load"
        self.metadata = {"title": "Page Title"}
        self.tables = []
        self.links = links or {}


@pytest.mark.asyncio
async def test_crawl_single_success():
    adapter = Crawl4AIAdapter(security=CrawlSecurity(allow_private_ips=True))

    mock_crawler = AsyncMock()
    mock_crawler.arun.return_value = FakeCrawlResult(
        url="http://127.0.0.1/test",
        markdown="# Test Heading\n\nBody content of test page.",
        success=True,
    )

    page = await adapter.crawl_single(
        url="http://127.0.0.1/test",
        crawler=mock_crawler,
    )

    assert page.success is True
    assert page.title == "Page Title"
    assert "Body content" in page.markdown
    assert page.content_hash != ""


@pytest.mark.asyncio
async def test_crawl_single_ssrf_blocked():
    adapter = Crawl4AIAdapter(security=CrawlSecurity(allow_private_ips=False))
    page = await adapter.crawl_single("http://127.0.0.1/secret")
    assert page.success is False
    assert "Security check failed" in page.error


@pytest.mark.asyncio
async def test_crawl_single_failure_handled():
    adapter = Crawl4AIAdapter(security=CrawlSecurity(allow_private_ips=True))

    mock_crawler = AsyncMock()
    mock_crawler.arun.return_value = FakeCrawlResult(
        url="http://127.0.0.1/404",
        success=False,
        status_code=404,
    )

    page = await adapter.crawl_single(
        url="http://127.0.0.1/404",
        crawler=mock_crawler,
    )
    assert page.success is False
    assert page.status_code == 404
    assert page.error == "Failed to load"


@pytest.mark.asyncio
async def test_crawl_bounded_depth_expansion(monkeypatch):
    adapter = Crawl4AIAdapter(security=CrawlSecurity(allow_private_ips=True))

    # Mock crawl_single to simulate multi-page response
    async def fake_crawl_single(url, depth=0, **kwargs):
        if url == "http://127.0.0.1/root":
            return ResearchPageResult(
                url=url,
                title="Root",
                markdown="# Root Page",
                content_hash="h_root",
                success=True,
                depth=depth,
                links=["http://127.0.0.1/child1", "http://127.0.0.1/child2"],
            )
        elif url == "http://127.0.0.1/child1":
            return ResearchPageResult(
                url=url,
                title="Child 1",
                markdown="# Child 1 Page",
                content_hash="h_child1",
                success=True,
                depth=depth,
                links=["http://127.0.0.1/grandchild"],
            )
        else:
            return ResearchPageResult(
                url=url,
                title=f"Page {url}",
                markdown=f"# Content for {url}",
                content_hash=f"h_{url}",
                success=True,
                depth=depth,
            )

    monkeypatch.setattr(adapter, "crawl_single", fake_crawl_single)

    mock_crawler = AsyncMock()
    results = await adapter.crawl_bounded(
        start_urls=["http://127.0.0.1/root"],
        max_pages=3,
        max_depth=2,
        mode=CrawlMode.CRAWL,
        crawler=mock_crawler,
    )

    assert len(results) == 3
    assert results[0].url == "http://127.0.0.1/root"
    assert results[1].url == "http://127.0.0.1/child1"
    assert results[2].url == "http://127.0.0.1/child2"
