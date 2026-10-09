"""Content normalization and deduplication for Crawl4AI web research."""
import hashlib
import re
from typing import List, Set
from backend.app.crawl4ai.schemas import ResearchPageResult


# Common website boilerplate artifacts to strip
_BOILERPLATE_PATTERNS = [
    re.compile(r"^.*?cookie\s*(policy|preferences|consent|settings).*?$", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^.*?(all rights reserved|copyright ©|\(c\) \d{4}).*?$", re.IGNORECASE | re.MULTILINE),
    re.compile(r"^\[?(privacy policy|terms of service|terms of use)\]?\(.*?\)$", re.IGNORECASE | re.MULTILINE),
]


def normalize_markdown(raw_markdown: str) -> str:
    """Normalize extracted Markdown: clean up whitespace, remove boilerplate, preserve structure."""
    if not raw_markdown:
        return ""

    text = raw_markdown.replace("\r\n", "\n").replace("\r", "\n")

    # Strip trailing whitespace on each line
    lines = [line.rstrip() for line in text.split("\n")]
    text = "\n".join(lines)

    # Collapse 3+ consecutive newlines to 2
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Strip common boilerplate lines (only if they appear isolated)
    for pattern in _BOILERPLATE_PATTERNS:
        text = pattern.sub("", text)

    # Final cleanup of consecutive newlines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def compute_content_hash(text: str) -> str:
    """Compute a deterministic SHA-256 hash of normalized text content."""
    normalized = re.sub(r"\s+", " ", (text or "").strip().lower())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def deduplicate_pages(pages: List[ResearchPageResult]) -> List[ResearchPageResult]:
    """Deduplicate pages based on content hash and canonical URL."""
    seen_hashes: Set[str] = set()
    seen_urls: Set[str] = set()
    unique: List[ResearchPageResult] = []

    for page in pages:
        # Standardize URL for comparison (drop trailing slash)
        canonical = (page.canonical_url or page.url or "").rstrip("/")
        if not canonical:
            continue

        if canonical in seen_urls:
            continue

        # If page failed, keep it for error reporting but don't dedup by hash
        if not page.success:
            seen_urls.add(canonical)
            unique.append(page)
            continue

        h = page.content_hash or compute_content_hash(page.markdown)
        if h and h in seen_hashes:
            # Duplicate content found at different URL
            continue

        if h:
            seen_hashes.add(h)
        seen_urls.add(canonical)
        unique.append(page)

    return unique
