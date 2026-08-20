"""File Service coordinating upload validation, storage, metadata parsing, and access."""
import json
import logging
import os
from typing import Any, Dict, List, Optional, Tuple

from backend.app.core.config import get_settings
from backend.app.db.models import FileDB
from backend.app.db.repositories.file_repo import FileRepository
from backend.app.files.storage import StorageManager
from backend.app.files.validation import FileValidationError, FileValidator

logger = logging.getLogger("nova.files.service")


class FileService:
    """Core service for managing user files, document preprocessing, and storage quotas."""

    def __init__(
        self,
        repo: FileRepository,
        storage: Optional[StorageManager] = None,
    ):
        self.repo = repo
        self.settings = get_settings()
        self.storage = storage or StorageManager(
            base_storage_path=self.settings.STORAGE_PATH,
            generated_storage_path=self.settings.GENERATED_FILES_PATH,
        )

    async def upload_file(
        self,
        file_bytes: bytes,
        filename: str,
        declared_mime: Optional[str] = None,
        conversation_id: Optional[str] = None,
        user_id: str = "default_user",
        project_id: str = "default_project",
    ) -> FileDB:
        """Validate, store, and persist an uploaded file."""
        # 1. Enforce user total storage quota
        storage_stats = await self.repo.count_files_and_storage(user_id=user_id)
        max_total_bytes = self.settings.MAX_TOTAL_USER_STORAGE_MB * 1024 * 1024
        if storage_stats["total_bytes"] + len(file_bytes) > max_total_bytes:
            raise FileValidationError(
                f"Total user storage limit of {self.settings.MAX_TOTAL_USER_STORAGE_MB} MB exceeded.",
                code="QUOTA_EXCEEDED",
            )

        # 2. Validate metadata
        clean_name, file_type, canonical_mime = FileValidator.validate_file_metadata(
            filename=filename,
            declared_mime=declared_mime,
            file_size_bytes=len(file_bytes),
            max_size_mb=self.settings.MAX_FILE_SIZE_MB,
        )

        # 3. Verify magic bytes signature
        FileValidator.verify_file_content_signature(
            header_bytes=file_bytes[:16],
            file_type=file_type,
        )

        # 4. Save to secure storage
        stored_filename, storage_path, sha256_hash, size_bytes = await self.storage.save_uploaded_bytes(
            content_bytes=file_bytes,
            original_filename=clean_name,
            file_type=file_type,
        )

        # 5. Extract initial basic metadata
        initial_meta: Dict[str, Any] = {
            "size_formatted": f"{size_bytes / 1024:.1f} KB" if size_bytes < 1024 * 1024 else f"{size_bytes / (1024 * 1024):.2f} MB",
            "file_type": file_type,
        }

        # 6. Persist to database
        file_obj = await self.repo.create_file(
            original_filename=clean_name,
            stored_filename=stored_filename,
            mime_type=canonical_mime,
            file_type=file_type,
            size_bytes=size_bytes,
            sha256=sha256_hash,
            storage_path=storage_path,
            user_id=user_id,
            project_id=project_id,
            conversation_id=conversation_id,
            meta_info=initial_meta,
        )

        logger.info(f"Successfully uploaded and persisted file id={file_obj.id}, name='{clean_name}'")
        return file_obj

    async def get_file(self, file_id: str) -> Optional[FileDB]:
        return await self.repo.get_file_by_id(file_id)

    async def list_files(
        self,
        conversation_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> List[FileDB]:
        return await self.repo.list_files(conversation_id=conversation_id, user_id=user_id)

    async def delete_file(self, file_id: str) -> bool:
        file_obj = await self.repo.get_file_by_id(file_id)
        if not file_obj:
            return False
        # Remove from physical disk
        self.storage.delete_file(file_obj.stored_filename)
        return await self.repo.mark_file_deleted(file_id)
