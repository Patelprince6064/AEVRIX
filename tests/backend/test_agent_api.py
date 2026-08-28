"""Integration tests for backend Agent API routes and Task Cancellation."""
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_agent_task_endpoints(authenticated_client: AsyncClient):
    # 1. Create conversation
    conv_res = await authenticated_client.post("/api/conversations", json={"title": "Agent API Test"})
    assert conv_res.status_code == 201
    conv_id = conv_res.json()["id"]

    # 2. Trigger stream chat to start a task
    stream_res = await authenticated_client.post(
        "/api/chat/stream",
        json={
            "conversation_id": conv_id,
            "message": "Calculate 120 * 15 and 500 / 4 and compare",
        },
    )
    assert stream_res.status_code == 200

    # Parse task_id from SSE stream
    task_id = None
    lines = stream_res.text.split("\n")
    import json
    for line in lines:
        if line.startswith("data:"):
            try:
                data = json.loads(line.replace("data:", "").strip())
                if "task_id" in data and data["task_id"]:
                    task_id = data["task_id"]
                    break
            except Exception:
                pass

    assert task_id is not None

    # 3. GET /api/agent/{task_id}
    task_res = await authenticated_client.get(f"/api/agent/{task_id}")
    assert task_res.status_code == 200
    task_data = task_res.json()
    assert task_data["id"] == task_id
    assert task_data["conversation_id"] == conv_id

    # 4. GET /api/agent/{task_id}/steps
    steps_res = await authenticated_client.get(f"/api/agent/{task_id}/steps")
    assert steps_res.status_code == 200
    steps_data = steps_res.json()
    assert isinstance(steps_data, list)

    # 5. POST /api/agent/{task_id}/cancel
    cancel_res = await authenticated_client.post(f"/api/agent/{task_id}/cancel")
    assert cancel_res.status_code == 200
    cancel_data = cancel_res.json()
    assert cancel_data["success"] is True
