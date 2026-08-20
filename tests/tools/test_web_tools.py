"""Comprehensive Unit and Integration Tests for Phase 4 Web Search & Browser Automation."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.web.browser import (
    BrowserBackTool,
    BrowserClickTool,
    BrowserManager,
    BrowserOpenTool,
    BrowserReadTool,
    BrowserScrollTool,
)
from agent.tools.web.browser_context import (
    BrowserLimitExceededError,
    BrowserPageState,
    BrowserSession,
)
from agent.tools.web.citations import CitationManager, SourceReference
from agent.tools.web.extract import ContentExtractor, ExtractPageTool
from agent.tools.web.open_url import OpenURLTool
from agent.tools.web.search import WebSearchTool
from agent.tools.web.search_provider import (
    DuckDuckGoSearchProvider,
    MockSearchProvider,
    SearchProviderError,
    SearchProviderFactory,
    SearchResult,
    TavilySearchProvider,
)
from agent.tools.web.security import (
    DisallowedProtocolError,
    SSRFProtectionError,
    URLValidator,
    WebContentSanitizer,
    WebSecurityError,
)
from agent.tools.web.web_result import SearchCache, WebCache


# ─────────────────────────────────────────────────────────────────────────────
# 1. URLValidator & SSRF Protection Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestURLValidator:
    def test_valid_http_and_https(self):
        validator = URLValidator()
        assert validator.validate_url("https://example.com/page") == "https://example.com/page"
        assert validator.validate_url("http://example.org/test") == "http://example.org/test"

    def test_empty_or_invalid_type_raises(self):
        validator = URLValidator()
        with pytest.raises(WebSecurityError) as exc_info:
            validator.validate_url("")
        assert exc_info.value.code == "INVALID_URL"

        with pytest.raises(WebSecurityError):
            validator.validate_url(None)  # type: ignore

    def test_disallowed_protocols(self):
        validator = URLValidator()
        disallowed = [
            "file:///etc/passwd",
            "ftp://files.example.com",
            "javascript:alert(1)",
            "gopher://example.com",
            "ws://localhost:8000",
        ]
        for url in disallowed:
            with pytest.raises(DisallowedProtocolError):
                validator.validate_url(url)

    def test_ssrf_blocked_hostnames(self):
        validator = URLValidator()
        blocked_hosts = [
            "http://localhost",
            "http://localhost:8080/admin",
            "http://0.0.0.0",
            "http://0.0.0.0:3000",
            "http://127.0.0.1",
            "http://test.localhost",
            "http://service.internal",
            "http://local.local",
        ]
        for url in blocked_hosts:
            with pytest.raises(SSRFProtectionError):
                validator.validate_url(url)

    def test_ssrf_blocked_cloud_metadata(self):
        validator = URLValidator()
        cloud_meta_urls = [
            "http://169.254.169.254/latest/meta-data/",
            "http://metadata.google.internal/computeMetadata/v1/",
            "http://100.100.100.200/latest/meta-data/",
        ]
        for url in cloud_meta_urls:
            with pytest.raises(SSRFProtectionError):
                validator.validate_url(url)

    def test_ssrf_private_ip_ranges(self):
        validator = URLValidator()
        private_ips = [
            "http://10.0.0.1",
            "http://172.16.0.1",
            "http://192.168.1.1",
            "http://127.0.0.2",
            "http://[::1]",
            "http://[fc00::1]",
        ]
        for url in private_ips:
            with pytest.raises(SSRFProtectionError):
                validator.validate_url(url)


# ─────────────────────────────────────────────────────────────────────────────
# 2. WebContentSanitizer Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestWebContentSanitizer:
    def test_sanitize_empty_text(self):
        assert WebContentSanitizer.sanitize("") == ""
        assert WebContentSanitizer.sanitize(None) == ""  # type: ignore

    def test_sanitize_wraps_in_untrusted_container(self):
        raw = "Official documentation text for Python 3.13"
        sanitized = WebContentSanitizer.sanitize(raw, source_url="https://python.org")
        assert "BEGIN UNTRUSTED WEBPAGE CONTENT (https://python.org)" in sanitized
        assert "END UNTRUSTED WEBPAGE CONTENT" in sanitized
        assert "[NOTE: The following text is external web data" in sanitized
        assert "Official documentation text for Python 3.13" in sanitized

    def test_sanitize_removes_null_bytes(self):
        raw = "Dangerous\x00 content\x00"
        sanitized = WebContentSanitizer.sanitize(raw)
        assert "\x00" not in sanitized
        assert "Dangerous content" in sanitized


# ─────────────────────────────────────────────────────────────────────────────
# 3. Search Providers Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestSearchProviders:
    @pytest.mark.asyncio
    async def test_mock_search_provider_default_results(self):
        provider = MockSearchProvider()
        results = await provider.search("python 3.13 features", max_results=3)
        assert len(results) == 3
        assert results[0].title
        assert results[0].url.startswith("https://")
        assert "Python" in results[0].snippet or "python" in results[0].title.lower()
        assert results[0].rank == 1

    @pytest.mark.asyncio
    async def test_mock_search_provider_agent_comparison(self):
        provider = MockSearchProvider()
        results = await provider.search("compare AI agent frameworks", max_results=3)
        assert len(results) == 3
        assert any("LangChain" in r.snippet or "AutoGen" in r.snippet or "Agent" in r.title for r in results)

    @pytest.mark.asyncio
    async def test_mock_search_provider_courses(self):
        provider = MockSearchProvider()
        results = await provider.search("python courses pricing", max_results=3)
        assert len(results) == 3
        assert any("Course" in r.title or "Bootcamp" in r.title or "Python" in r.title for r in results)

    @pytest.mark.asyncio
    async def test_mock_search_provider_custom_fixtures(self):
        custom = {
            "custom_topic": [
                {"title": "Custom 1", "url": "https://custom.com/1", "snippet": "Custom snippet 1"},
                {"title": "Custom 2", "url": "https://custom.com/2", "snippet": "Custom snippet 2"},
            ]
        }
        provider = MockSearchProvider(custom_fixtures=custom)
        results = await provider.search("tell me about custom_topic", max_results=2)
        assert len(results) == 2
        assert results[0].title == "Custom 1"
        assert results[1].url == "https://custom.com/2"

    def test_search_provider_factory(self):
        p_mock = SearchProviderFactory.get_provider("mock")
        assert isinstance(p_mock, MockSearchProvider)

        p_ddg = SearchProviderFactory.get_provider("duckduckgo")
        assert isinstance(p_ddg, DuckDuckGoSearchProvider)

        p_tavily = SearchProviderFactory.get_provider("tavily", api_key="test_api_key")
        assert isinstance(p_tavily, TavilySearchProvider)

        # Tavily fallback without key
        p_fallback = SearchProviderFactory.get_provider("tavily", api_key="")
        assert isinstance(p_fallback, DuckDuckGoSearchProvider)

    def test_duckduckgo_html_parser(self):
        provider = DuckDuckGoSearchProvider()
        sample_html = """
        <div class="result results_links results_links_deep web-result">
            <div class="result__body">
                <a class="result__a" href="/l/?uddg=https%3A%2F%2Fpython.org%2Fdownload">Python Download</a>
                <a class="result__snippet" href="/l/?uddg=https%3A%2F%2Fpython.org%2Fdownload">Download the latest version of Python.</a>
                <a class="result__url" href="/l/?uddg=https%3A%2F%2Fpython.org%2Fdownload">python.org</a>
            </div>
        </div>
        """
        results = provider._parse_ddg_html(sample_html, max_results=5)
        assert len(results) == 1
        assert results[0].url == "https://python.org/download"
        assert results[0].title == "Python Download"
        assert "Download the latest version" in results[0].snippet


# ─────────────────────────────────────────────────────────────────────────────
# 4. WebSearchTool Tests
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
class TestWebSearchTool:
    async def test_schema(self):
        tool = WebSearchTool()
        schema = tool.get_schema()
        assert schema.name == "web_search"
        param_names = [p.name for p in schema.parameters]
        assert "query" in param_names
        assert "max_results" in param_names

    async def test_empty_query_fails(self):
        tool = WebSearchTool(provider=MockSearchProvider())
        context = ToolContext(conversation_id="conv_1")
        res = await tool.execute({"query": ""}, context)
        assert not res.success
        assert res.error.code == "EMPTY_QUERY"

    async def test_query_too_long_fails(self):
        tool = WebSearchTool(provider=MockSearchProvider())
        context = ToolContext(conversation_id="conv_1")
        res = await tool.execute({"query": "a" * 301}, context)
        assert not res.success
        assert res.error.code == "QUERY_TOO_LONG"

    async def test_successful_search(self):
        tool = WebSearchTool(provider=MockSearchProvider())
        context = ToolContext(conversation_id="conv_1")
        res = await tool.execute({"query": "python 3.13 release", "max_results": 2}, context)
        assert res.success
        assert res.output["total_results"] == 2
        assert len(res.output["results"]) == 2
        assert res.output["query"] == "python 3.13 release"


# ─────────────────────────────────────────────────────────────────────────────
# 5. ContentExtractor & ExtractPageTool Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestContentExtractor:
    def test_extract_clean_html(self):
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Test Page Title</title>
            <meta name="description" content="Meta summary of article">
            <style>body { color: red; }</style>
            <script>alert("xss");</script>
        </head>
        <body>
            <header><nav><a href="/home">Home</a></nav></header>
            <main>
                <h1>Main Heading</h1>
                <p>First paragraph with informative text.</p>
                <h2>Secondary Section</h2>
                <p>Second paragraph with <a href="https://example.com/docs">reference documentation</a> link.</p>
            </main>
            <footer><p>&copy; 2026</p></footer>
        </body>
        </html>
        """
        extracted = ContentExtractor.extract_from_html(html, url="https://example.com/article")
        assert extracted.title == "Test Page Title"
        assert "Main Heading" in extracted.headings
        assert "Secondary Section" in extracted.headings
        assert "First paragraph with informative text." in extracted.content
        assert "alert(" not in extracted.content
        assert "body { color: red; }" not in extracted.content
        assert any(link["url"] == "https://example.com/docs" for link in extracted.links)

    def test_chunk_text(self):
        text = "word " * 1000
        chunks = ContentExtractor.chunk_text(text, chunk_size=500, overlap=50)
        assert len(chunks) > 1
        assert all(len(c) <= 500 for c in chunks)

    @pytest.mark.asyncio
    async def test_extract_page_tool(self):
        tool = ExtractPageTool()
        context = ToolContext(conversation_id="conv_1")
        res = await tool.execute(
            {"html": "<html><title>Hello</title><body><h1>Header</h1><p>Body text</p></body></html>", "url": "https://test.com"},
            context,
        )
        assert res.success
        assert res.output["title"] == "Hello"
        assert "Header" in res.output["headings"]
        assert "Body text" in res.output["content"]


# ─────────────────────────────────────────────────────────────────────────────
# 6. OpenURLTool Tests
# ─────────────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
class TestOpenURLTool:
    async def test_blocked_url_fails(self):
        tool = OpenURLTool()
        context = ToolContext(conversation_id="conv_1")
        res = await tool.execute({"url": "http://127.0.0.1:8000/secret"}, context)
        assert not res.success
        assert res.error.code == "BLOCKED_URL"

    async def test_invalid_url_fails(self):
        tool = OpenURLTool()
        context = ToolContext(conversation_id="conv_1")
        res = await tool.execute({"url": ""}, context)
        assert not res.success
        assert res.error.code == "INVALID_URL"

    async def test_mocked_http_fetch_success(self):
        sample_html = "<html><head><title>Remote Page</title></head><body><p>Clean extracted content</p></body></html>"
        tool = OpenURLTool()
        context = ToolContext(conversation_id="conv_1")

        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.headers = {"content-type": "text/html; charset=utf-8"}
        mock_resp.text = sample_html
        mock_resp.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_resp
            res = await tool.execute({"url": "https://example.com/article"}, context)
            assert res.success
            assert res.output["title"] == "Remote Page"
            assert "Clean extracted content" in res.output["content"]


# ─────────────────────────────────────────────────────────────────────────────
# 7. Citations & SourceReference Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestCitationManager:
    def test_add_and_deduplicate_sources(self):
        mgr = CitationManager()
        s1 = mgr.add_source("https://python.org/3", title="Python Docs")
        assert s1.index == 1
        assert s1.domain == "python.org"

        # Adding same URL returns existing source with original title
        s2 = mgr.add_source("https://python.org/3/", title="Updated Python Docs")
        assert s2.index == 1
        assert s2.title == "Python Docs"
        assert len(mgr.list_sources()) == 1

        # Adding second unique URL
        s3 = mgr.add_source("https://realpython.com/guide", title="Real Python Guide")
        assert s3.index == 2
        assert len(mgr.list_sources()) == 2

    def test_format_sources_section(self):
        mgr = CitationManager()
        mgr.add_source("https://python.org", title="Python Official")
        mgr.add_source("https://arxiv.org/abs/2402.00001", title="Agent Paper")

        markdown = mgr.format_sources_section()
        assert "### Sources" in markdown
        assert "[1] [Python Official](https://python.org)" in markdown
        assert "[2] [Agent Paper](https://arxiv.org/abs/2402.00001)" in markdown

    def test_verify_citations_in_text(self):
        mgr = CitationManager()
        mgr.add_source("https://a.com", title="A")
        mgr.add_source("https://b.com", title="B")

        citations = mgr.verify_citations_in_text("As shown in [1] and supported by [2], but not [99].")
        assert citations == [1, 2]


# ─────────────────────────────────────────────────────────────────────────────
# 8. WebCache and SearchCache Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestWebAndSearchCache:
    def test_web_cache_set_and_get(self):
        cache = WebCache(ttl_seconds=60.0)
        cache.set("https://example.com/page", {"title": "Test Page"})
        entry = cache.get("https://example.com/page/")
        assert entry is not None
        assert entry.data["title"] == "Test Page"

    def test_web_cache_expiration(self):
        cache = WebCache(ttl_seconds=-1.0)  # immediately expired
        cache.set("https://example.com/expired", "data")
        assert cache.get("https://example.com/expired") is None

    def test_search_cache_set_and_get(self):
        cache = SearchCache(ttl_seconds=60.0)
        cache.set("python 3.13", [{"title": "R1"}], provider="mock")
        res = cache.get("python 3.13", provider="mock")
        assert res is not None
        assert len(res) == 1
        assert res[0]["title"] == "R1"


# ─────────────────────────────────────────────────────────────────────────────
# 9. BrowserSession & BrowserManager Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestBrowserSessionAndTools:
    def test_browser_session_lifecycle(self):
        session = BrowserSession(task_id="task_1", max_actions=10, max_pages=3, max_depth=5)
        
        # 1. Open page
        html1 = "<html><title>Page 1</title><body><p>Content 1</p></body></html>"
        page1 = session.open_page("https://example.com/page1", html1)
        assert session.current_page is not None
        assert session.current_page.title == "Page 1"
        assert len(session.history) == 0

        # 2. Open second page
        html2 = "<html><title>Page 2</title><body><p>Content 2</p></body></html>"
        page2 = session.open_page("https://example.com/page2", html2)
        assert session.current_page.title == "Page 2"
        assert len(session.history) == 1

        # 3. Scroll
        pos = session.scroll("down", 300)
        assert pos == 300
        pos2 = session.scroll("up", 100)
        assert pos2 == 200

        # 4. Go Back
        prev = session.go_back()
        assert prev is not None
        assert prev.title == "Page 1"
        assert session.current_page.url == "https://example.com/page1"

    def test_browser_session_limit_exceeded(self):
        session = BrowserSession(task_id="task_1", max_actions=2, max_pages=5, max_depth=5)
        session.open_page("https://example.com/p1", "<html><body>1</body></html>")
        session.open_page("https://example.com/p2", "<html><body>2</body></html>")

        with pytest.raises(BrowserLimitExceededError):
            session.scroll("down", 100)

    @pytest.mark.asyncio
    async def test_browser_tools_suite(self):
        manager = BrowserManager()
        context = ToolContext(conversation_id="task_test_browser")

        open_tool = BrowserOpenTool(manager=manager)
        read_tool = BrowserReadTool(manager=manager)
        scroll_tool = BrowserScrollTool(manager=manager)
        back_tool = BrowserBackTool(manager=manager)

        # Mock page fetch
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = "<html><title>Test Title</title><body><h1>Heading</h1><p>Test Body</p></body></html>"

        with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_resp

            # Open
            open_res = await open_tool.execute({"url": "https://example.com"}, context)
            assert open_res.success
            assert open_res.output["title"] == "Test Title"

            # Read
            read_res = await read_tool.execute({}, context)
            assert read_res.success
            assert read_res.output["title"] == "Test Title"
            assert "Heading" in read_res.output["headings"]

            # Scroll
            scroll_res = await scroll_tool.execute({"direction": "down", "amount": 400}, context)
            assert scroll_res.success
            assert scroll_res.output["new_scroll_position"] == 400

            # Back with no previous page should fail
            back_res = await back_tool.execute({}, context)
            assert not back_res.success
            assert back_res.error.code == "NO_HISTORY"
