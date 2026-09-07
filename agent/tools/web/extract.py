"""Web Content Extraction and HTML Cleaning for AEVRIX Agent."""
from dataclasses import dataclass, field
from html.parser import HTMLParser
import logging
import os
import re
import sys
import time
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

# Ensure project root is in sys.path when executed directly
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema
from agent.tools.web.security import URLValidator, WebContentSanitizer

logger = logging.getLogger("nova.tools.web.extract")


@dataclass
class ExtractedContent:
    """Structured representation of extracted webpage content."""
    title: str
    url: str
    content: str
    headings: List[str] = field(default_factory=list)
    links: List[Dict[str, str]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    character_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "content": self.content,
            "headings": self.headings,
            "links": self.links,
            "metadata": self.metadata,
            "character_count": self.character_count,
        }


class _HTMLSanitizingParser(HTMLParser):
    """Clean HTML parser that strips boilerplate, scripts, styles, navigation, and ads."""

    DISCARD_TAGS = {
        "script", "style", "noscript", "svg", "form", "nav", "footer",
        "header", "aside", "select", "option", "canvas", "iframe",
    }
    BLOCK_TAGS = {
        "p", "div", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr",
        "article", "section", "main", "blockquote", "pre",
    }

    def __init__(self, base_url: str = ""):
        super().__init__()
        self.base_url = base_url
        self.title = ""
        self.meta_description = ""
        self.meta_author = ""
        self.meta_date = ""
        self.headings: List[str] = []
        self.links: List[Dict[str, str]] = []
        self.text_chunks: List[str] = []

        self._in_title = False
        self._current_heading_tag = None
        self._current_heading_text: List[str] = []
        self._current_link_href = None
        self._current_link_text: List[str] = []
        self._discard_stack: List[str] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]):
        tag_lower = tag.lower()
        attr_dict = {k.lower(): (v or "") for k, v in attrs}

        class_and_id = (attr_dict.get("class", "") + " " + attr_dict.get("id", "")).lower()
        if any(bp in class_and_id for bp in ["cookie", "gdpr", "advertisement", "nav-menu", "site-footer", "social-share"]):
            self._discard_stack.append(tag_lower)
            return

        if tag_lower in self.DISCARD_TAGS:
            self._discard_stack.append(tag_lower)
            return

        if self._discard_stack:
            return

        if tag_lower == "title":
            self._in_title = True
        elif tag_lower.startswith("h") and len(tag_lower) == 2 and tag_lower[1].isdigit():
            self._current_heading_tag = tag_lower
            self._current_heading_text = []
        elif tag_lower == "a":
            href = attr_dict.get("href")
            if href:
                full_href = urljoin(self.base_url, href) if self.base_url else href
                if full_href.startswith("http://") or full_href.startswith("https://"):
                    self._current_link_href = full_href
                    self._current_link_text = []
        elif tag_lower == "meta":
            name = attr_dict.get("name", "").lower()
            prop = attr_dict.get("property", "").lower()
            content = attr_dict.get("content", "")
            if name == "description" or prop == "og:description":
                self.meta_description = content
            elif name == "author" or prop == "article:author":
                self.meta_author = content
            elif name in ("date", "pubdate") or prop in ("article:published_time",):
                self.meta_date = content

    def handle_endtag(self, tag: str):
        tag_lower = tag.lower()

        if self._discard_stack:
            if self._discard_stack[-1] == tag_lower:
                self._discard_stack.pop()
            return

        if tag_lower == "title":
            self._in_title = False
        elif tag_lower == self._current_heading_tag:
            heading = "".join(self._current_heading_text).strip()
            if heading:
                self.headings.append(heading)
                self.text_chunks.append(f"\n\n### {heading}\n")
            self._current_heading_tag = None
            self._current_heading_text = []
        elif tag_lower == "a" and self._current_link_href:
            link_text = "".join(self._current_link_text).strip()
            if link_text and len(self.links) < 30:
                self.links.append({"text": link_text[:100], "url": self._current_link_href})
            self._current_link_href = None
            self._current_link_text = []
        elif tag_lower in self.BLOCK_TAGS:
            self.text_chunks.append("\n")

    def handle_data(self, data: str):
        if self._discard_stack:
            return
        cleaned_data = data.strip()
        if not cleaned_data:
            return
        if self._in_title:
            self.title += " " + cleaned_data
        elif self._current_heading_tag:
            self._current_heading_text.append(cleaned_data)
        elif self._current_link_href:
            self._current_link_text.append(cleaned_data)
            self.text_chunks.append(cleaned_data + " ")
        else:
            self.text_chunks.append(cleaned_data + " ")


class ContentExtractor:
    """Extracts, cleans, and chunks webpage content."""

    MAX_PAGE_CHARS = 30000
    DEFAULT_CHUNK_SIZE = 4000

    @classmethod
    def extract_from_html(cls, html: str, url: str = "", max_chars: int = 30000) -> ExtractedContent:
        """Parse raw HTML, remove noise, and return structured ExtractedContent."""
        if not html:
            return ExtractedContent(title="", url=url, content="", character_count=0)

        parser = _HTMLSanitizingParser(base_url=url)
        try:
            parser.feed(html)
        except Exception as e:
            logger.warning(f"HTML parsing warning: {str(e)}")

        raw_text = "".join(parser.text_chunks)
        cleaned_text = re.sub(r"[ \t]+", " ", raw_text)
        cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text).strip()

        limit = min(max_chars, cls.MAX_PAGE_CHARS)
        truncated_text = cleaned_text[:limit]

        sanitized_content = WebContentSanitizer.sanitize(truncated_text, source_url=url)

        meta = {}
        if parser.meta_description:
            meta["description"] = parser.meta_description
        if parser.meta_author:
            meta["author"] = parser.meta_author
        if parser.meta_date:
            meta["published_date"] = parser.meta_date

        title = parser.title.strip() or urlparse(url).netloc or "Webpage"

        return ExtractedContent(
            title=title,
            url=url,
            content=sanitized_content,
            headings=parser.headings[:15],
            links=parser.links[:20],
            metadata=meta,
            character_count=len(sanitized_content),
        )

    @classmethod
    def chunk_text(cls, text: str, chunk_size: int = 4000, overlap: int = 200) -> List[str]:
        """Deterministic text chunking for LLM context management."""
        if not text:
            return []
        chunks = []
        start = 0
        text_len = len(text)
        while start < text_len:
            end = min(start + chunk_size, text_len)
            chunks.append(text[start:end])
            start += chunk_size - overlap
        return chunks


class ExtractPageTool(BaseTool):
    """Tool to extract and clean content from raw webpage HTML."""

    name = "extract_page"
    description = (
        "Extract, clean, and structure the readable text, headings, and links from webpage HTML content. "
        "Strips out ads, scripts, navigation, and noise."
    )
    permission_level: PermissionLevel = PermissionLevel.SAFE
    category: str = "web"

    def __init__(self, max_page_chars: int = 30000):
        self.max_page_chars = max_page_chars

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="html",
                    type="string",
                    description="The raw HTML or markup string to extract and clean.",
                    required=True,
                ),
                ParameterProperty(
                    name="url",
                    type="string",
                    description="The source URL of the page (for link resolution and metadata).",
                    required=False,
                    default="",
                ),
            ],
        )

    async def execute(self, arguments: Dict[str, Any], context: ToolContext) -> ToolResult:
        html = arguments.get("html", "")
        url = arguments.get("url", "")

        if not html or not isinstance(html, str):
            return ToolResult.fail(
                tool_name=self.name,
                code="EMPTY_HTML",
                message="Parameter 'html' must be a non-empty string.",
            )

        try:
            extracted = ContentExtractor.extract_from_html(
                html=html,
                url=str(url),
                max_chars=self.max_page_chars,
            )
            return ToolResult.ok(
                tool_name=self.name,
                output=extracted.to_dict(),
                metadata={"url": url, "chars": extracted.character_count},
            )
        except Exception as e:
            return ToolResult.fail(
                tool_name=self.name,
                code="EXTRACTION_FAILED",
                message=f"Page extraction failed: {str(e)}",
            )


if __name__ == "__main__":
    import json

    sample_html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Sample Webpage</title>
        <meta name="description" content="A demonstration of ContentExtractor.">
    </head>
    <body>
        <nav><a href="/home">Home</a></nav>
        <h1>Article Header</h1>
        <p>This is a paragraph with key information about the agent.</p>
        <a href="https://example.com/docs">Documentation Link</a>
        <script>console.log('remove me');</script>
    </body>
    </html>
    """
    print("=" * 60)
    print(" ContentExtractor Demo")
    print("=" * 60)
    result = ContentExtractor.extract_from_html(sample_html, url="https://example.com")
    print(f"[*] Title: {result.title}")
    print(f"[*] Headings: {result.headings}")
    print(f"[*] Links: {result.links}")
    print(f"[*] Characters: {result.character_count}")
    print(f"[*] Content:\n{result.content}")
    print("=" * 60)
    print("[OK] ContentExtractor executed successfully!")
