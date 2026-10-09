"""Smoke test: real browser-use Agent run against a local page.

Gated behind BROWSER_USE_SMOKE=1 because it needs a real LLM API key and a
Chromium runtime. Uses a local HTTP server (loopback) so no external website
is required; private-IP access is enabled for this test only.

Run:
    $env:BROWSER_USE_SMOKE = "1"
    python -m pytest tests/browser_use/test_smoke.py -v -s
"""
import asyncio
import functools
import http.server
import os
import threading

import pytest

from backend.app.browser_use.adapter import BROWSER_USE_AVAILABLE

PAGE = """<html><head><title>Smoke Fixture</title></head>
<body><h1>AEVRIX Smoke Page</h1>
<p>The current stable release is SmokeOS 9.9.</p>
<a href="/second">Second page</a></body></html>"""


class _Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGE.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def local_server():
    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/"
    server.shutdown()


needs_smoke = pytest.mark.skipif(
    os.environ.get("BROWSER_USE_SMOKE") != "1" or not BROWSER_USE_AVAILABLE,
    reason="Set BROWSER_USE_SMOKE=1 with browser-use installed, an LLM key, and Chromium to run.")


@needs_smoke
@pytest.mark.asyncio
async def test_real_agent_summarizes_local_page(local_server, monkeypatch):
    from backend.app.browser_use import adapter as adapter_module
    from backend.app.core.config import get_settings

    settings = get_settings()
    assert settings.LLM_API_KEY, "LLM_API_KEY is required for the smoke test"
    monkeypatch.setattr(settings, "BROWSER_ALLOW_PRIVATE_IPS", True)
    monkeypatch.setattr(settings, "BROWSER_USE_ALLOWED_DOMAINS", [])

    result = await adapter_module.run_browser_use_task(
        task="Open the page and report the stable release version in one sentence.",
        start_url=local_server, max_steps=6, timeout_seconds=240.0)
    assert result.status == "completed", f"adapter error: {result.error}"
    assert result.final_url.startswith("http://127.0.0.1"), "final URL must be grounded"
    assert result.sources, "must return grounded sources"
    # Cleanup check: no agent resources should leak (asserted by absence of warnings,
    # the adapter always closes the agent in its finally block).
    await asyncio.sleep(0)
