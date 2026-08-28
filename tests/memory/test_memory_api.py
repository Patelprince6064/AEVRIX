"""Integration tests for Memory API endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_memory_api_crud_endpoints(authenticated_client: AsyncClient):
    # 1. Create Memory
    payload = {
        "content": "NOVA Agent uses React and Vite frontend.",
        "memory_type": "project",
        "importance": 0.85,
        "confidence": 1.0,
        "source_type": "user_explicit",
    }
    resp = await authenticated_client.post("/api/memory", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["content"] == payload["content"]
    assert data["memory_type"] == "project"
    mem_id = data["id"]

    # 2. Get Memory by ID
    resp_get = await authenticated_client.get(f"/api/memory/{mem_id}")
    assert resp_get.status_code == 200
    assert resp_get.json()["id"] == mem_id

    # 3. List Memories
    resp_list = await authenticated_client.get("/api/memory?memory_type=project")
    assert resp_list.status_code == 200
    list_data = resp_list.json()
    assert list_data["total"] >= 1

    # 4. Search Memories
    resp_search = await authenticated_client.get("/api/memory/search?q=frontend")
    assert resp_search.status_code == 200
    search_data = resp_search.json()
    assert search_data["total"] >= 1

    # 5. Update Memory
    resp_patch = await authenticated_client.patch(f"/api/memory/{mem_id}", json={"content": "NOVA Agent uses Next.js frontend."})
    assert resp_patch.status_code == 200
    assert resp_patch.json()["content"] == "NOVA Agent uses Next.js frontend."

    # 6. Delete Memory
    resp_del = await authenticated_client.delete(f"/api/memory/{mem_id}")
    assert resp_del.status_code == 200
    assert resp_del.json()["deleted"] is True

    # 7. Get deleted memory should return 404
    resp_get_after = await authenticated_client.get(f"/api/memory/{mem_id}")
    assert resp_get_after.status_code == 404


@pytest.mark.asyncio
async def test_memory_settings_endpoints(authenticated_client: AsyncClient):
    # 1. Get Settings
    resp = await authenticated_client.get("/api/settings/memory")
    assert resp.status_code == 200
    data = resp.json()
    assert data["enabled"] is True

    # 2. Patch Settings (disable memory)
    resp_patch = await authenticated_client.patch("/api/settings/memory", json={"enabled": False, "min_importance": 0.75})
    assert resp_patch.status_code == 200
    patch_data = resp_patch.json()
    assert patch_data["enabled"] is False
    assert patch_data["min_importance"] == 0.75

    # 3. Creating memory while disabled should be rejected
    resp_create = await authenticated_client.post(
        "/api/memory",
        json={"content": "Should not be saved.", "memory_type": "semantic"},
    )
    assert resp_create.status_code == 400

    # 4. Re-enable memory
    await authenticated_client.patch("/api/settings/memory", json={"enabled": True})
