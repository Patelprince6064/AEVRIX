"""Unit tests for CrawlSecurity: URL validation, SSRF, DNS rebinding, and allowlists."""
import pytest
from backend.app.crawl4ai.security import CrawlSecurity


@pytest.fixture
def security():
    return CrawlSecurity()


def test_scheme_validation(security):
    assert security.validate_url("https://example.com/docs").is_valid
    assert security.validate_url("http://example.com/docs").is_valid

    assert not security.validate_url("file:///etc/passwd").is_valid
    assert not security.validate_url("javascript:alert(1)").is_valid
    assert not security.validate_url("data:text/html,<h1>bad</h1>").is_valid
    assert not security.validate_url("ftp://ftp.example.com").is_valid
    assert not security.validate_url("gopher://example.com").is_valid


def test_private_ip_rejection(security):
    assert not security.validate_url("http://127.0.0.1/status").is_valid
    assert not security.validate_url("http://localhost:8000").is_valid
    assert not security.validate_url("http://10.0.0.5/api").is_valid
    assert not security.validate_url("http://192.168.1.1/admin").is_valid
    assert not security.validate_url("http://172.16.0.1/").is_valid
    assert not security.validate_url("http://169.254.169.254/latest/meta-data").is_valid


def test_domain_allowlist():
    sec = CrawlSecurity(allowed_domains=["example.com", "docs.python.org"])
    assert sec.validate_url("https://example.com/page").is_valid
    assert sec.validate_url("https://sub.example.com/page").is_valid
    assert sec.validate_url("https://docs.python.org/3/").is_valid
    assert not sec.validate_url("https://malicious.com/").is_valid


def test_domain_blocklist():
    sec = CrawlSecurity(blocked_domains=["blocked.com"])
    assert not sec.validate_url("https://blocked.com/index").is_valid
    assert not sec.validate_url("https://sub.blocked.com/index").is_valid
    assert sec.validate_url("https://safe.com/index").is_valid


@pytest.mark.asyncio
async def test_async_dns_resolution(security):
    # Loopback or private IPs should fail DNS validation
    valid, reason = await security.validate_destination_async("http://127.0.0.1/")
    assert not valid
    assert "private" in reason.lower() or "blocked" in reason.lower()

    # Public domain should succeed
    valid, reason = await security.validate_destination_async("https://example.com")
    assert valid
    assert reason is None


@pytest.mark.asyncio
async def test_allow_private_ips_override():
    sec = CrawlSecurity(allow_private_ips=True)
    valid, _ = await sec.validate_destination_async("http://127.0.0.1:8080/test")
    assert valid
