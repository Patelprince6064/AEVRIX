"""Unit tests for content normalization and deduplication."""
from backend.app.crawl4ai.normalizer import (
    compute_content_hash,
    deduplicate_pages,
    normalize_markdown,
)
from backend.app.crawl4ai.schemas import ResearchPageResult


def test_normalize_whitespace_and_newlines():
    raw = "Heading\n\n\n\n\nParagraph text with trailing spaces   \n\n\nAnother line"
    normalized = normalize_markdown(raw)
    assert "\n\n\n" not in normalized
    assert "Paragraph text with trailing spaces\n\nAnother line" in normalized


def test_boilerplate_removal():
    raw = (
        "# Real Content\n\n"
        "This is important documentation.\n\n"
        "Accept All Cookie Preferences\n\n"
        "Copyright © 2026 All Rights Reserved\n\n"
        "More real content."
    )
    cleaned = normalize_markdown(raw)
    assert "# Real Content" in cleaned
    assert "This is important documentation." in cleaned
    assert "More real content." in cleaned
    assert "Accept All Cookie Preferences" not in cleaned
    assert "Copyright © 2026 All Rights Reserved" not in cleaned


def test_deterministic_content_hash():
    text1 = "# Hello World\n\nThis is content."
    text2 = "# hello world\n\nthis is content.   "
    h1 = compute_content_hash(text1)
    h2 = compute_content_hash(text2)
    assert h1 == h2
    assert len(h1) == 64  # SHA-256


def test_deduplicate_pages():
    p1 = ResearchPageResult(
        url="https://example.com/p1",
        title="Page 1",
        markdown="# Unique Content 1",
        content_hash=compute_content_hash("# Unique Content 1"),
        success=True,
    )
    p2 = ResearchPageResult(
        url="https://example.com/p2",
        title="Page 2",
        markdown="# Unique Content 2",
        content_hash=compute_content_hash("# Unique Content 2"),
        success=True,
    )
    # p3 is duplicate content of p1 at different URL
    p3 = ResearchPageResult(
        url="https://example.com/p3",
        title="Page 3",
        markdown="# Unique Content 1",
        content_hash=compute_content_hash("# Unique Content 1"),
        success=True,
    )
    # p4 is exact duplicate URL of p2
    p4 = ResearchPageResult(
        url="https://example.com/p2/",
        title="Page 2 Dupe",
        markdown="# Unique Content 2",
        content_hash=compute_content_hash("# Unique Content 2"),
        success=True,
    )

    unique = deduplicate_pages([p1, p2, p3, p4])
    assert len(unique) == 2
    assert unique[0].url == "https://example.com/p1"
    assert unique[1].url == "https://example.com/p2"
