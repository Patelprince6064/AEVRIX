"""Test conversation endpoints."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_conversation(authenticated_client: AsyncClient):
    response = await authenticated_client.post("/api/conversations", json={"title": "Test Chat"})
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["title"] == "Test Chat"


@pytest.mark.asyncio
async def test_list_conversations(authenticated_client: AsyncClient):
    # Create 2 chats
    await authenticated_client.post("/api/conversations", json={"title": "Chat 1"})
    await authenticated_client.post("/api/conversations", json={"title": "Chat 2"})

    response = await authenticated_client.get("/api/conversations")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2


@pytest.mark.asyncio
async def test_get_conversation_detail(authenticated_client: AsyncClient):
    create_resp = await authenticated_client.post("/api/conversations", json={"title": "Detail Chat"})
    conv_id = create_resp.json()["id"]

    response = await authenticated_client.get(f"/api/conversations/{conv_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == conv_id
    assert data["title"] == "Detail Chat"
    assert "messages" in data
    assert isinstance(data["messages"], list)


@pytest.mark.asyncio
async def test_rename_conversation(authenticated_client: AsyncClient):
    create_resp = await authenticated_client.post("/api/conversations", json={"title": "Old Name"})
    conv_id = create_resp.json()["id"]

    patch_resp = await authenticated_client.patch(
        f"/api/conversations/{conv_id}", json={"title": "New Cool Name"}
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["title"] == "New Cool Name"

    # Verify via get
    get_resp = await authenticated_client.get(f"/api/conversations/{conv_id}")
    assert get_resp.json()["title"] == "New Cool Name"


@pytest.mark.asyncio
async def test_delete_conversation(authenticated_client: AsyncClient):
    create_resp = await authenticated_client.post("/api/conversations", json={"title": "To Delete"})
    conv_id = create_resp.json()["id"]

    del_resp = await authenticated_client.delete(f"/api/conversations/{conv_id}")
    assert del_resp.status_code == 204

    # Verify not found
    get_resp = await authenticated_client.get(f"/api/conversations/{conv_id}")
    assert get_resp.status_code == 404
    assert get_resp.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"


@pytest.mark.asyncio
async def test_conversation_not_found(authenticated_client: AsyncClient):
    response = await authenticated_client.get("/api/conversations/non-existent-uuid-12345")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "CONVERSATION_NOT_FOUND"


@pytest.mark.asyncio
async def test_unauthenticated_access(client: AsyncClient):
    """Test that unauthenticated access is denied."""
    response = await client.get("/api/conversations")
    assert response.status_code == 401
