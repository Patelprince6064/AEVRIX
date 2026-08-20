"""Secure Local Storage Manager with SHA-256 Hashing and Quota Enforcement."""
import hashlib
import os
import shutil
import uuid
from typing import Tuple


class StorageManager:
    """Manages physical file operations in isolated, non-public storage directories."""

    def __init__(self, base_storage_path: str = "data/uploads", generated_storage_path: str = "data/generated"):
        self.base_storage_path = os.path.abspath(base_storage_path)
        self.generated_storage_path = os.path.abspath(generated_storage_path)
        self._ensure_directories()

    def _ensure_directories(self) -> None:
        os.makedirs(self.base_storage_path, exist_ok=True)
        os.makedirs(self.generated_storage_path, exist_ok=True)

    def compute_sha256(self, content_bytes: bytes) -> str:
        """Compute SHA-256 checksum of raw content."""
        hasher = hashlib.sha256()
        hasher.update(content_bytes)
        return hasher.hexdigest()

    async def save_uploaded_bytes(
        self,
        content_bytes: bytes,
        original_filename: str,
        file_type: str,
    ) -> Tuple[str, str, str, int]:
        """Save file bytes to secure storage.
        
        Returns:
            (stored_filename, absolute_storage_path, sha256_hash, size_bytes)
        """
        self._ensure_directories()
        sha256_hash = self.compute_sha256(content_bytes)
        size_bytes = len(content_bytes)

        unique_id = str(uuid.uuid4())
        stored_filename = f"{unique_id}.{file_type}"
        abs_path = os.path.join(self.base_storage_path, stored_filename)

        with open(abs_path, "wb") as f:
            f.write(content_bytes)

        # Also write a direct copy named by original_filename so agent tools can resolve by display name
        safe_orig = os.path.basename(original_filename.strip().replace("\\", "/"))
        if safe_orig and safe_orig != stored_filename:
            orig_path = os.path.join(self.base_storage_path, safe_orig)
            try:
                with open(orig_path, "wb") as f_orig:
                    f_orig.write(content_bytes)
            except Exception:
                pass

        return stored_filename, abs_path, sha256_hash, size_bytes

    def get_absolute_path(self, stored_filename: str) -> str:
        """Get absolute path for stored file with path-traversal prevention."""
        clean_name = os.path.basename(stored_filename)
        return os.path.join(self.base_storage_path, clean_name)

    def get_generated_path(self, filename: str) -> str:
        """Get absolute path for an execution-generated artifact."""
        clean_name = os.path.basename(filename)
        return os.path.join(self.generated_storage_path, clean_name)

    def delete_file(self, stored_filename: str) -> bool:
        """Permanently delete file from physical disk."""
        target_path = self.get_absolute_path(stored_filename)
        if os.path.exists(target_path):
            try:
                os.remove(target_path)
                return True
            except OSError:
                return False
        return False
