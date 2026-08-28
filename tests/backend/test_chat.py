"""Test chat endpoints and SSE streaming."""
import json
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_send_chat_message_sync(authenticated_client: AsyncClient):
    create_resp = await authenticated_client.post("/api/conversations", json={"title": "Chat Test"})
    conv_id = create_resp.json()["id"]

    response = await authenticated_client.post(
        "/api/chat?stream=false",
        json={"conversation_id": conv_id, "message": "Hello NOVA"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "user_message" in data
    assert "assistant_message" in data
    assert data["user_message"]["content"] == "Hello NOVA"
    assert len(data["assistant_message"]["content"]) > 0

    # Verify messages saved in conversation
    conv_resp = await authenticated_client.get(f"/api/conversations/{conv_id}")
    conv_data = conv_resp.json()
    assert len(conv_data["messages"]) == 2
    assert conv_data["messages"][0]["role"] == "user"
    assert conv_data["messages"][1]["role"] == "assistant"


@pytest.mark.asyncio
async def test_send_chat_message_streaming(authenticated_client: AsyncClient):
    create_resp = await authenticated_client.post("/api/conversations", json={"title": "Stream Test"})
    conv_id = create_resp.json()["id"]

    response = await authenticated_client.post(
        "/api/chat/stream",
        json={"conversation_id": conv_id, "message": "Can you give me python code?"},
    )
    assert response.status_code == 200
    assert "text/event-stream" in response.headers.get("content-type", "")

    events = []
    for line in response.text.split("\n"):
        line = line.strip()
        if line.startswith("data:"):
            payload = json.loads(line.replace("data:", "").strip())
            events.append(payload)

    # Check event sequence
    event_types = [e["type"] for e in events]
    assert "user_message" in event_types
    assert "chunk" in event_types
    assert "done" in event_types

    # Verify conversation history updated in DB
    conv_resp = await authenticated_client.get(f"/api/conversations/{conv_id}")
    conv_data = conv_resp.json()
    assert len(conv_data["messages"]) == 2


@pytest.mark.asyncio
async def test_empty_message_validation(authenticated_client: AsyncClient):
    create_resp = await authenticated_client.post("/api/conversations", json={"title": "Empty Test"})
    conv_id = create_resp.json()["id"]

    response = await authenticated_client.post(
        "/api/chat?stream=false",
        json={"conversation_id": conv_id, "message": "   "},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_chat_nonexistent_conversation(authenticated_client: AsyncClient):
    response = await authenticated_client.post(
        "/api/chat?stream=false",
        json={"conversation_id": "non-existent-conv-id", "message": "Hello"},
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_unauthenticated_chat(client: AsyncClient):
    """Test that unauthenticated chat is denied."""
    response = await client.post(
        "/api/chat?stream=false",
        json={"conversation_id": "test", "message": "Hello"},
    )
    assert response.status_code == 401
