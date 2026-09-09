"""SSE event system for mission progress streaming."""
import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("nova.mission.events")


class MissionEventBus:
    """Central event bus for mission SSE events."""

    def __init__(self):
        self._subscribers: Dict[str, List[Callable]] = {}
        self._global_subscribers: List[Callable] = []

    def subscribe(self, mission_id: str, callback: Callable) -> None:
        if mission_id not in self._subscribers:
            self._subscribers[mission_id] = []
        self._subscribers[mission_id].append(callback)

    def subscribe_global(self, callback: Callable) -> None:
        self._global_subscribers.append(callback)

    def unsubscribe(self, mission_id: str, callback: Callable) -> None:
        if mission_id in self._subscribers:
            try:
                self._subscribers[mission_id].remove(callback)
            except ValueError:
                pass

    def unsubscribe_global(self, callback: Callable) -> None:
        try:
            self._global_subscribers.remove(callback)
        except ValueError:
            pass

    async def emit(self, event_type: str, data: Dict[str, Any], mission_id: Optional[str] = None) -> None:
        event = {
            "type": event_type,
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            **data,
        }
        sse_payload = f"data: {json.dumps(event)}\n\n"

        targets = list(self._global_subscribers)
        if mission_id and mission_id in self._subscribers:
            targets.extend(self._subscribers[mission_id])

        for cb in targets:
            try:
                if asyncio.iscoroutinefunction(cb):
                    await cb(sse_payload)
                else:
                    cb(sse_payload)
            except Exception as e:
                logger.warning("Mission event forward error: %s", e)

    def get_mission_stream(self, mission_id: str):
        """Create an async generator for SSE streaming of a specific mission."""

        async def event_generator():
            queue: asyncio.Queue = asyncio.Queue()

            async def on_event(sse_data: str):
                await queue.put(sse_data)

            self.subscribe(mission_id, on_event)
            try:
                while True:
                    try:
                        data = await asyncio.wait_for(queue.get(), timeout=30.0)
                        yield data
                    except asyncio.TimeoutError:
                        yield ": keepalive\n\n"
            finally:
                self.unsubscribe(mission_id, on_event)

        return event_generator()


_event_bus: Optional[MissionEventBus] = None


def get_mission_event_bus() -> MissionEventBus:
    global _event_bus
    if _event_bus is None:
        _event_bus = MissionEventBus()
    return _event_bus
