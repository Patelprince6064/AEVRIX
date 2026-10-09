"""Adapter between AEVRIX and the Crawl4AI web extraction library.

Responsibilities:
- Encapsulates Crawl4AI imports and API calls.
- Runs asynchronous single-page and bounded multi-page crawls.
- Enforces URL security on starting and discovered links.
- Extracts clean markdown, page titles, tables, and link metadata.
- Normalizes outcomes into ResearchPageResult.
- Handles timeouts, rate limits, and network errors safely.
- Cleans up crawler and browser resources in all code paths.
"""
import asyncio
import time
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urljoin, urlparse

from backend.app.core.config import get_settings
from backend.app.core.logging import logger
from backend.app.crawl4ai.normalizer import compute_content_hash, deduplicate_pages, normalize_markdown
from backend.app.crawl4ai.schemas import CrawlMode, ResearchPageResult
from backend.app.crawl4ai.security import CrawlSecurity

try:
    from crawl4ai import AsyncWebCrawler, BrowserConfig, CacheMode, CrawlerRunConfig
    CRAWL4AI_AVAILABLE = True
    _IMPORT_ERROR: Optional[str] = None
except Exception as exc:  # pragma: no cover
    AsyncWebCrawler = None  # type: ignore
    BrowserConfig = None  # type: ignore
    CrawlerRunConfig = None  # type: ignore
    CacheMode = None  # type: ignore
    CRAWL4AI_AVAILABLE = False
    _IMPORT_ERROR = str(exc)


class Crawl4AIConfigError(RuntimeError):
    """Raised when Crawl4AI is unavailable or disabled."""


class Crawl4AIAdapter:
    """Adapter executing web research crawls via Crawl4AI."""

    def __init__(self, security: Optional[CrawlSecurity] = None):
        self.security = security or CrawlSecurity()

    def _check_available(self) -> None:
        if not CRAWL4AI_AVAILABLE:
            raise Crawl4AIConfigError(
                f"crawl4ai is not installed or failed to import: {_IMPORT_ERROR}. "
                "Install with: pip install crawl4ai"
            )
        settings = get_settings()
        if not getattr(settings, "CRAWL4AI_ENABLED", True):
            raise Crawl4AIConfigError("Crawl4AI web research is disabled in configuration (CRAWL4AI_ENABLED=false)")

    def _extract_links(self, raw_links: Any, base_url: str) -> List[str]:
        """Safely extract valid URLs from crawl4ai links dictionary/list."""
        links: List[str] = []
        if isinstance(raw_links, dict):
            # Often structured as {"internal": [...], "external": [...]}
            candidates = raw_links.get("internal", []) + raw_links.get("external", [])
            for item in candidates:
                if isinstance(item, dict) and "href" in item:
                    u = item["href"]
                elif isinstance(item, str):
                    u = item
                else:
                    continue
                full_url = urljoin(base_url, u).split("#")[0].strip()
                if full_url.startswith("http://") or full_url.startswith("https://"):
                    links.append(full_url)
        elif isinstance(raw_links, list):
            for item in raw_links:
                if isinstance(item, dict) and "href" in item:
                    u = item["href"]
                elif isinstance(item, str):
                    u = item
                else:
                    continue
                full_url = urljoin(base_url, u).split("#")[0].strip()
                if full_url.startswith("http://") or full_url.startswith("https://"):
                    links.append(full_url)
        return list(dict.fromkeys(links))  # preserve order, unique

    def _extract_tables(self, raw_tables: Any) -> List[Dict[str, Any]]:
        """Extract structured table data if available."""
        tables: List[Dict[str, Any]] = []
        if isinstance(raw_tables, list):
            for item in raw_tables:
                if isinstance(item, dict):
                    tables.append(item)
        return tables

    async def crawl_single(
        self,
        url: str,
        timeout_seconds: float = 60.0,
        depth: int = 0,
        crawler: Optional[Any] = None,
    ) -> ResearchPageResult:
        """Crawl a single webpage safely and extract clean content."""
        self._check_available()

        # Pre-navigation URL and SSRF check
        valid, reason = await self.security.validate_destination_async(url)
        if not valid:
            return ResearchPageResult(
                url=url,
                title="",
                markdown="",
                success=False,
                error=f"Security check failed: {reason}",
                depth=depth,
            )

        run_config = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            word_count_threshold=5,
            page_timeout=int(timeout_seconds * 1000),
            verbose=False,
        )

        async def _run_with(c: Any) -> ResearchPageResult:
            try:
                res = await asyncio.wait_for(c.arun(url=url, config=run_config), timeout=timeout_seconds)
                if not res.success:
                    return ResearchPageResult(
                        url=url,
                        title="",
                        markdown="",
                        success=False,
                        status_code=getattr(res, "status_code", None),
                        error=getattr(res, "error_message", "Crawl failed"),
                        depth=depth,
                    )

                # Revalidate after redirects
                final_url = getattr(res, "redirected_url", None) or getattr(res, "url", url) or url
                if final_url != url:
                    f_valid, f_reason = await self.security.validate_destination_async(final_url)
                    if not f_valid:
                        return ResearchPageResult(
                            url=url,
                            canonical_url=final_url,
                            success=False,
                            error=f"Redirect destination blocked: {f_reason}",
                            depth=depth,
                        )

                raw_md = ""
                if getattr(res, "markdown", None) is not None:
                    raw_md = str(res.markdown)
                elif getattr(res, "cleaned_html", None):
                    raw_md = str(res.cleaned_html)

                clean_md = normalize_markdown(raw_md)
                content_hash = compute_content_hash(clean_md)

                meta = getattr(res, "metadata", {}) or {}
                title = meta.get("title") or ""
                if not title and clean_md:
                    # Fallback title from first heading
                    for line in clean_md.split("\n"):
                        if line.startswith("# "):
                            title = line.lstrip("# ").strip()
                            break

                tables = self._extract_tables(getattr(res, "tables", []))
                links = self._extract_links(getattr(res, "links", {}), final_url)

                return ResearchPageResult(
                    url=url,
                    canonical_url=final_url,
                    title=title,
                    markdown=clean_md,
                    content_hash=content_hash,
                    status_code=getattr(res, "status_code", 200),
                    success=True,
                    depth=depth,
                    tables=tables,
                    links=links,
                )
            except asyncio.TimeoutError:
                return ResearchPageResult(
                    url=url,
                    success=False,
                    error=f"Extraction timed out after {timeout_seconds}s",
                    depth=depth,
                )
            except Exception as exc:
                logger.warning(f"[Crawl4AIAdapter] Failed to crawl {url}: {exc}")
                return ResearchPageResult(
                    url=url,
                    success=False,
                    error=str(exc),
                    depth=depth,
                )

        if crawler is not None:
            return await _run_with(crawler)

        browser_config = BrowserConfig(headless=True, verbose=False)
        async with AsyncWebCrawler(config=browser_config) as local_crawler:
            return await _run_with(local_crawler)

    async def crawl_bounded(
        self,
        start_urls: List[str],
        max_pages: int = 5,
        max_depth: int = 2,
        mode: CrawlMode = CrawlMode.CRAWL,
        timeout_seconds: float = 120.0,
        allowed_domains: Optional[List[str]] = None,
        crawler: Optional[Any] = None,
    ) -> List[ResearchPageResult]:
        """Perform a bounded crawl (BFS) across start URLs up to max_pages and max_depth."""
        self._check_available()

        if allowed_domains:
            self.security.allowed_domains = {d.strip().lower() for d in allowed_domains if d.strip()}

        max_pages = max(1, min(max_pages, 15))
        max_depth = max(1, min(max_depth, 3))
        deadline = time.time() + timeout_seconds

        results: List[ResearchPageResult] = []
        visited_urls: Set[str] = set()
        queue: List[tuple[str, int]] = [(u, 0) for u in start_urls]

        async def _run_bounded(active_crawler: Any) -> List[ResearchPageResult]:
            while queue and len(results) < max_pages:
                if time.time() > deadline:
                    logger.warning("[Crawl4AIAdapter] Crawl deadline reached; halting bounded crawl.")
                    break

                current_url, current_depth = queue.pop(0)
                norm_current = current_url.rstrip("/")
                if norm_current in visited_urls:
                    continue
                visited_urls.add(norm_current)

                page_timeout = max(10.0, min(30.0, deadline - time.time()))
                page_res = await self.crawl_single(
                    url=current_url,
                    timeout_seconds=page_timeout,
                    depth=current_depth,
                    crawler=active_crawler,
                )
                results.append(page_res)

                # If single mode, stop immediately
                if mode == CrawlMode.SINGLE:
                    break

                # Expand queue if depth allows and page was successful
                if page_res.success and current_depth < max_depth:
                    parsed_start = urlparse(current_url)
                    base_domain = (parsed_start.hostname or "").lower()

                    for child_url in page_res.links:
                        norm_child = child_url.rstrip("/")
                        if norm_child in visited_urls:
                            continue
                        parsed_child = urlparse(child_url)
                        child_domain = (parsed_child.hostname or "").lower()

                        # Ensure child domain stays within target domain or allowlist
                        if self.security.allowed_domains:
                            if not any(child_domain == d or child_domain.endswith(f".{d}") for d in self.security.allowed_domains):
                                continue
                        else:
                            # Stay on same domain by default
                            if child_domain != base_domain and not child_domain.endswith(f".{base_domain}"):
                                continue

                        queue.append((child_url, current_depth + 1))

            return deduplicate_pages(results)

        if crawler is not None:
            return await _run_bounded(crawler)

        browser_config = BrowserConfig(headless=True, verbose=False)
        async with AsyncWebCrawler(config=browser_config) as local_crawler:
            return await _run_bounded(local_crawler)
