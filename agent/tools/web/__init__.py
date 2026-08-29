"""AEVRIX Web Tools, Security, Browser Automation, and Citations Subsystem."""
from agent.tools.web.browser import (
    BrowserBackTool,
    BrowserClickTool,
    BrowserManager,
    BrowserOpenTool,
    BrowserReadTool,
    BrowserScrollTool,
)
from agent.tools.web.browser_context import BrowserPageState, BrowserSession
from agent.tools.web.citations import CitationManager, SourceReference
from agent.tools.web.extract import ContentExtractor, ExtractPageTool
from agent.tools.web.open_url import OpenURLTool
from agent.tools.web.search import WebSearchTool
from agent.tools.web.search_provider import (
    DuckDuckGoSearchProvider,
    MockSearchProvider,
    SearchProvider,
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

__all__ = [
    # Search
    "WebSearchTool",
    "SearchProvider",
    "SearchResult",
    "DuckDuckGoSearchProvider",
    "MockSearchProvider",
    "TavilySearchProvider",
    "SearchProviderFactory",
    # Page reading & extraction
    "OpenURLTool",
    "ExtractPageTool",
    "ContentExtractor",
    # Browser
    "BrowserManager",
    "BrowserSession",
    "BrowserPageState",
    "BrowserOpenTool",
    "BrowserReadTool",
    "BrowserScrollTool",
    "BrowserBackTool",
    "BrowserClickTool",
    # Citations & Cache
    "SourceReference",
    "CitationManager",
    "WebCache",
    "SearchCache",
    # Security
    "URLValidator",
    "WebContentSanitizer",
    "WebSecurityError",
    "SSRFProtectionError",
    "DisallowedProtocolError",
]
