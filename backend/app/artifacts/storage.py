"""Secure artifact storage management."""
import os
import shutil
import json
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from backend.app.core.config import get_settings
from backend.app.core.logging import logger
from backend.app.artifacts.base import ArtifactMetadata, ArtifactStatus, ArtifactFormat, EXTENSIONS
from backend.app.artifacts.security import ArtifactSecurity


class ArtifactStorage:
    """Manages artifact file storage with user isolation."""

    def __init__(self):
        settings = get_settings()
        self.base_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "..", "data", "artifacts"
        )
        os.makedirs(self.base_dir, exist_ok=True)

    def _user_dir(self, user_id: str) -> str:
        """Get or create a user-specific storage directory."""
        safe_user = ArtifactSecurity.sanitize_filename(user_id)
        user_dir = os.path.join(self.base_dir, safe_user)
        os.makedirs(user_dir, exist_ok=True)
        return user_dir

    def _artifact_path(self, user_id: str, artifact_id: str, filename: str) -> str:
        """Get the full path for an artifact file."""
        return os.path.join(self._user_dir(user_id), f"{artifact_id}_{filename}")

    def store(
        self,
        user_id: str,
        artifact_id: str,
        source_path: str,
        filename: str,
    ) -> str:
        """Store an artifact file, returning the stored path."""
        dest = self._artifact_path(user_id, artifact_id, filename)

        if not ArtifactSecurity.validate_path(self._user_dir(user_id), dest):
            raise ValueError("Path traversal detected in artifact storage")

        shutil.copy2(source_path, dest)
        logger.info("Artifact stored: %s -> %s", source_path, dest)
        return dest

    def get_path(self, user_id: str, artifact_id: str, filename: str) -> Optional[str]:
        """Get the path to an artifact if it exists and belongs to the user."""
        path = self._artifact_path(user_id, artifact_id, filename)
        if os.path.exists(path):
            return path
        return None

    def delete(self, user_id: str, artifact_id: str, filename: str) -> bool:
        """Delete an artifact file."""
        path = self._artifact_path(user_id, artifact_id, filename)
        if os.path.exists(path):
            try:
                os.remove(path)
                logger.info("Artifact deleted: %s", path)
                return True
            except OSError as e:
                logger.error("Failed to delete artifact %s: %s", path, e)
                return False
        return False

    def get_file_size(self, path: str) -> int:
        """Get file size in bytes."""
        try:
            return os.path.getsize(path)
        except OSError:
            return 0

    def list_user_artifacts(self, user_id: str) -> List[str]:
        """List all artifact filenames for a user."""
        user_dir = self._user_dir(user_id)
        if not os.path.exists(user_dir):
            return []
        return [
            f for f in os.listdir(user_dir)
            if os.path.isfile(os.path.join(user_dir, f))
        ]

    def cleanup_expired(self, user_id: str, artifacts: List[ArtifactMetadata]) -> int:
        """Delete expired artifacts. Returns count of deleted files."""
        deleted = 0
        now = datetime.now(tz=timezone.utc)
        for artifact in artifacts:
            if artifact.expires_at and artifact.expires_at < now:
                if self.delete(user_id, artifact.id, artifact.filename):
                    deleted += 1
        return deleted
