"""Smoke test: real Crawl4AI extraction run against a controlled local test fixture.

Gated behind CRAWL4AI_SMOKE=1 because it launches a real Chromium instance.
Uses a local loopback HTTP server so no external websites are required.

To run:
    $env:CRAWL4AI_SMOKE = "1"
    python -m pytest tests/crawl4ai/test_smoke.py -v -s
"""
import http.server
import os
import threading
import pytest

from backend.app.crawl4ai.adapter import CRAWL4AI_AVAILABLE, Crawl4AIAdapter
from backend.app.crawl4ai.security import CrawlSecurity

LOCAL_PAGE_HTML = """<!DOCTYPE html>
<html>
<head><title>Crawl4AI Smoke Test Page</title></head>
<body>
  <h1>Architecture Documentation</h1>
  <p>AEVRIX Phase 2 integrates Crawl4AI for web research and RAG knowledge extraction.</p>
  <h2>Key Specifications</h2>
  <table>
    <thead><tr><th>Feature</th><th>Status</th></tr></thead>
    <tbody><tr><td>Extraction</td><td>Active</td></tr></tbody>
  </table>
  <a href="/child">Next Child Page</a>
</body>
</html>"""


class _LocalSmokeHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = LOCAL_PAGE_HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def local_smoke_server():
    server = http.server.HTTPServer(("127.0.0.1", 0), _LocalSmokeHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    yield f"http://127.0.0.1:{port}/"
    server.shutdown()


needs_smoke = pytest.mark.skipif(
    os.environ.get("CRAWL4AI_SMOKE") != "1" or not CRAWL4AI_AVAILABLE,
    reason="Set CRAWL4AI_SMOKE=1 with crawl4ai and browser installed to run smoke test.",
)


@needs_smoke
@pytest.mark.asyncio
async def test_real_crawler_extracts_local_page(local_smoke_server):
    sec = CrawlSecurity(allow_private_ips=True)
    adapter = Crawl4AIAdapter(security=sec)

    page = await adapter.crawl_single(local_smoke_server, timeout_seconds=60.0)
    assert page.success is True, f"Failed: {page.error}"
    assert "Architecture Documentation" in page.markdown
    assert "Crawl4AI" in page.markdown
    assert page.content_hash != ""
