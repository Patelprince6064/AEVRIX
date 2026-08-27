"""Integration tests for computer-use API endpoints."""
import pytest
from httpx import AsyncClient, ASGITransport
from backend.app.main import app


@pytest.mark.asyncio
class TestComputerUseAPI:
    """Tests for computer-use API routes."""

    async def test_create_session(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/computer/sessions", json={})
            assert resp.status_code == 201
            data = resp.json()
            assert "session_id" in data
            assert data["status"] == "created"

    async def test_list_sessions(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            await client.post("/api/computer/sessions", json={})
            resp = await client.get("/api/computer/sessions")
            assert resp.status_code == 200
            assert isinstance(resp.json(), list)

    async def test_get_session(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.get(f"/api/computer/sessions/{sid}")
            assert resp.status_code == 200
            assert resp.json()["session_id"] == sid

    async def test_start_session(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.post(f"/api/computer/sessions/{sid}/start")
            assert resp.status_code == 200
            assert resp.json()["status"] in ("ready", "running")

    async def test_pause_resume_session(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            await client.post(f"/api/computer/sessions/{sid}/start")
            pause_resp = await client.post(f"/api/computer/sessions/{sid}/pause")
            assert pause_resp.status_code == 200
            resume_resp = await client.post(f"/api/computer/sessions/{sid}/resume")
            assert resume_resp.status_code == 200

    async def test_cancel_session(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.post(f"/api/computer/sessions/{sid}/cancel")
            assert resp.status_code == 200
            assert resp.json()["status"] == "cancelled"

    async def test_execute_action(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            await client.post(f"/api/computer/sessions/{sid}/start")
            resp = await client.post(f"/api/computer/sessions/{sid}/actions", json={
                "action_type": "click",
                "target": "Submit button",
            })
            assert resp.status_code == 200
            assert resp.json().get("success") is True

    async def test_get_actions(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.get(f"/api/computer/sessions/{sid}/actions")
            assert resp.status_code == 200

    async def test_get_status(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.get(f"/api/computer/sessions/{sid}/status")
            assert resp.status_code == 200

    async def test_get_checkpoint(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.get(f"/api/computer/sessions/{sid}/checkpoint")
            assert resp.status_code == 200
            assert "session_id" in resp.json()

    async def test_terminate_session(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.post(f"/api/computer/sessions/{sid}/terminate")
            assert resp.status_code == 200
            assert resp.json()["status"] == "terminated"

    async def test_get_nonexistent_session(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.get("/api/computer/sessions/nonexistent")
            assert resp.status_code == 404

    async def test_get_screenshots(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.get(f"/api/computer/sessions/{sid}/screenshots")
            assert resp.status_code == 200

    async def test_get_verification(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.get(f"/api/computer/sessions/{sid}/verification")
            assert resp.status_code == 200

    async def test_get_recovery(self):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            create_resp = await client.post("/api/computer/sessions", json={})
            sid = create_resp.json()["session_id"]
            resp = await client.get(f"/api/computer/sessions/{sid}/recovery")
            assert resp.status_code == 200
