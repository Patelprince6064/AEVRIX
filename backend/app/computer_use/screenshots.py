"""Screenshot management for computer-use sessions."""
import base64
import hashlib
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from backend.app.core.logging import logger


class ScreenshotRecord:
    def __init__(self, screenshot_id: str, session_id: str, data_b64: str = "",
                 metadata: Optional[Dict] = None):
        self.screenshot_id = screenshot_id
        self.session_id = session_id
        self.data_b64 = data_b64
        self.checksum = hashlib.sha256(data_b64.encode()).hexdigest()[:16] if data_b64 else ""
        self.metadata = metadata or {}
        self.created_at = datetime.now(tz=timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "screenshot_id": self.screenshot_id,
            "session_id": self.session_id,
            "checksum": self.checksum,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
        }


class ScreenshotManager:
    """Manages screenshot capture, storage, and retrieval for computer-use sessions."""

    def __init__(self, storage_path: str = "data/computer_use/screenshots", max_per_session: int = 50):
        self.storage_path = storage_path
        self.max_per_session = max_per_session
        self._screenshots: Dict[str, List[ScreenshotRecord]] = {}
        os.makedirs(storage_path, exist_ok=True)

    def capture(self, session_id: str, image_data: bytes,
                viewport: Optional[Dict] = None,
                metadata: Optional[Dict] = None) -> Optional[ScreenshotRecord]:
        session_shots = self._screenshots.setdefault(session_id, [])
        if len(session_shots) >= self.max_per_session:
            logger.warning(f"Screenshot limit reached for session {session_id}")
            return None
        import uuid
        shot_id = str(uuid.uuid4())
        data_b64 = base64.b64encode(image_data).decode("utf-8")
        meta = metadata or {}
        if viewport:
            meta["viewport"] = viewport
        record = ScreenshotRecord(
            screenshot_id=shot_id,
            session_id=session_id,
            data_b64=data_b64,
            metadata=meta,
        )
        session_dir = os.path.join(self.storage_path, session_id)
        os.makedirs(session_dir, exist_ok=True)
        filepath = os.path.join(session_dir, f"{shot_id}.png")
        with open(filepath, "wb") as f:
            f.write(image_data)
        session_shots.append(record)
        return record

    def capture_placeholder(self, session_id: str, description: str = "",
                            viewport: Optional[Dict] = None) -> Optional[ScreenshotRecord]:
        session_shots = self._screenshots.setdefault(session_id, [])
        if len(session_shots) >= self.max_per_session:
            return None
        import uuid
        shot_id = str(uuid.uuid4())
        meta = {"description": description}
        if viewport:
            meta["viewport"] = viewport
        record = ScreenshotRecord(
            screenshot_id=shot_id,
            session_id=session_id,
            data_b64="",
            metadata=meta,
        )
        session_shots.append(record)
        return record

    def retrieve(self, session_id: str, screenshot_id: str) -> Optional[ScreenshotRecord]:
        for shot in self._screenshots.get(session_id, []):
            if shot.screenshot_id == screenshot_id:
                return shot
        return None

    def list_session_screenshots(self, session_id: str) -> List[Dict]:
        return [s.to_dict() for s in self._screenshots.get(session_id, [])]

    def delete(self, session_id: str, screenshot_id: str) -> bool:
        shots = self._screenshots.get(session_id, [])
        for i, shot in enumerate(shots):
            if shot.screenshot_id == screenshot_id:
                shots.pop(i)
                filepath = os.path.join(self.storage_path, session_id, f"{screenshot_id}.png")
                if os.path.exists(filepath):
                    os.remove(filepath)
                return True
        return False

    def cleanup_session(self, session_id: str) -> int:
        shots = self._screenshots.pop(session_id, [])
        session_dir = os.path.join(self.storage_path, session_id)
        if os.path.exists(session_dir):
            import shutil
            shutil.rmtree(session_dir, ignore_errors=True)
        return len(shots)
