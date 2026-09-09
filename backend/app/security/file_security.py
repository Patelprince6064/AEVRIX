"""File Security for Phase 22.

Enhanced file upload/download security with archive protection,
path traversal defense, and content validation.
"""
import logging
import os
import re
import zipfile
from typing import List, Optional, Set, Tuple

from backend.app.core.config import get_settings

logger = logging.getLogger("nova.security.file")
settings = get_settings()

SAFE_EXTENSIONS = {
    ".txt", ".csv", ".json", ".pdf", ".docx", ".xlsx", ".pptx",
    ".md", ".html", ".xml", ".yaml", ".yml", ".toml",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg",
}

DANGEROUS_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".sh", ".bash", ".ps1", ".msi", ".com",
    ".scr", ".pif", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh",
    ".jar", ".class", ".py", ".pyc", ".rb", ".pl", ".cgi",
    ".dll", ".so", ".dylib", ".app", ".deb", ".rpm",
}

MAX_FILENAME_LENGTH = 255
MAX_PATH_COMPONENT = 255
ARCHIVE_MAX_FILES = 100
ARCHIVE_MAX_EXTRACT_SIZE = 100 * 1024 * 1024  # 100MB
ARCHIVE_MAX_COMPRESSED_RATIO = 20


class FileSecurityValidator:
    """Validates file uploads and downloads for security."""

    def __init__(self):
        self._blocked_extensions: Set[str] = set(DANGEROUS_EXTENSIONS)
        self._allowed_extensions: Set[str] = set(SAFE_EXTENSIONS)

    def validate_upload(
        self,
        filename: str,
        content_type: str,
        file_size: int,
        content_bytes: Optional[bytes] = None,
    ) -> Tuple[bool, str]:
        clean_name = self.sanitize_filename(filename)
        if not clean_name:
            return False, "Invalid filename"

        if len(clean_name) > MAX_FILENAME_LENGTH:
            return False, "Filename too long"

        ext = os.path.splitext(clean_name)[1].lower()
        if ext in self._blocked_extensions:
            return False, f"File type not allowed: {ext}"

        if file_size > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
            return False, f"File too large: {file_size} bytes (max: {settings.MAX_FILE_SIZE_MB}MB)"

        if content_bytes and ext == ".zip":
            valid, reason = self.validate_archive(content_bytes)
            if not valid:
                return False, f"Archive validation failed: {reason}"

        if content_bytes and ext in (".pdf", ".docx", ".xlsx", ".pptx"):
            if not self._validate_magic_bytes(content_bytes, ext):
                return False, f"File content does not match extension {ext}"

        if content_type and ext:
            if not self._validate_content_type(content_type, ext):
                logger.warning("Content type mismatch: %s vs %s", content_type, ext)

        return True, "File validated"

    def validate_download(
        self,
        file_path: str,
        user_id: str,
        owner_id: str,
    ) -> Tuple[bool, str]:
        if user_id != owner_id:
            return False, "Access denied: not file owner"

        real_path = os.path.realpath(file_path)
        if not real_path.startswith(os.path.realpath(settings.STORAGE_PATH)):
            return False, "Path traversal detected"

        return True, "Download validated"

    def sanitize_filename(self, filename: str) -> str:
        if not filename:
            return ""

        filename = os.path.basename(filename)

        filename = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f-\x9f]', '', filename)

        filename = filename.strip('. ')

        if not filename:
            return ""

        if len(filename) > MAX_FILENAME_LENGTH:
            name, ext = os.path.splitext(filename)
            filename = name[:MAX_FILENAME_LENGTH - len(ext)] + ext

        return filename

    def validate_archive(self, archive_bytes: bytes) -> Tuple[bool, str]:
        try:
            import io
            with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
                file_list = zf.namelist()

                if len(file_list) > ARCHIVE_MAX_FILES:
                    return False, f"Too many files in archive: {len(file_list)}"

                total_size = 0
                for info in zf.infolist():
                    if info.filename.startswith('/') or '..' in info.filename:
                        return False, f"Path traversal in archive: {info.filename}"

                    total_size += info.file_size

                    ratio = info.compress_size / max(info.file_size, 1)
                    if ratio > ARCHIVE_MAX_COMPRESSED_RATIO:
                        return False, f"Zip bomb detected: compression ratio {ratio:.1f}"

                if total_size > ARCHIVE_MAX_EXTRACT_SIZE:
                    return False, f"Archive too large when extracted: {total_size} bytes"

                for name in file_list:
                    ext = os.path.splitext(name)[1].lower()
                    if ext in self._blocked_extensions:
                        return False, f"Dangerous file in archive: {name}"

        except zipfile.BadZipFile:
            return False, "Invalid zip file"
        except Exception as e:
            return False, f"Archive validation error: {str(e)[:100]}"

    def _validate_magic_bytes(self, content: bytes, expected_ext: str) -> bool:
        if not content or len(content) < 4:
            return False

        magic_signatures = {
            ".pdf": [b"%PDF"],
            ".docx": [b"PK\x03\x04"],
            ".xlsx": [b"PK\x03\x04"],
            ".pptx": [b"PK\x03\x04"],
            ".png": [b"\x89PNG"],
            ".jpg": [b"\xff\xd8\xff"],
            ".jpeg": [b"\xff\xd8\xff"],
            ".gif": [b"GIF8"],
            ".zip": [b"PK\x03\x04"],
        }

        signatures = magic_signatures.get(expected_ext, [])
        if not signatures:
            return True

        return any(content.startswith(sig) for sig in signatures)

    def _validate_content_type(self, content_type: str, extension: str) -> bool:
        type_ext_map = {
            "application/pdf": ".pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation": ".pptx",
            "text/plain": ".txt",
            "text/csv": ".csv",
            "application/json": ".json",
            "text/markdown": ".md",
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/gif": ".gif",
        }

        expected = type_ext_map.get(content_type)
        if expected and expected != extension:
            return False
        return True

    def is_safe_path(self, path: str, allowed_base: str) -> bool:
        try:
            real_path = os.path.realpath(path)
            real_base = os.path.realpath(allowed_base)
            return real_path.startswith(real_base)
        except (ValueError, OSError):
            return False

    def detect_path_traversal(self, path: str) -> bool:
        dangerous = [
            '..', '../', '..\\', '..\\',
            '%2e%2e', '%2e%2e%2f', '%2e%2e/',
            '..%2f', '..%5c',
            '....//', '....\\\\',
        ]
        path_lower = path.lower()
        return any(d in path_lower for d in dangerous)


_file_validator: Optional[FileSecurityValidator] = None


def get_file_validator() -> FileSecurityValidator:
    global _file_validator
    if _file_validator is None:
        _file_validator = FileSecurityValidator()
    return _file_validator
