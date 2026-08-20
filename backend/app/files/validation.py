"""File Validation, Signature Verification, and Security Sanitization."""
import os
import re
from typing import Optional, Set, Tuple

# Supported extensions and canonical MIME types
SUPPORTED_FILE_TYPES = {
    "txt": "text/plain",
    "csv": "text/csv",
    "json": "application/json",
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "md": "text/markdown",
    "markdown": "text/markdown",
}

# Known Magic Byte Signatures
MAGIC_SIGNATURES = {
    "pdf": b"%PDF-",
    "zip_pk": b"PK\x03\x04",  # docx, xlsx are zip-based
}

# Explicitly Disallowed Dangerous Executable / Script Extensions
DISALLOWED_EXTENSIONS: Set[str] = {
    "exe", "bat", "cmd", "sh", "bash", "bin", "app", "dll", "so", "vbs",
    "ps1", "scr", "jar", "msi", "com", "pif", "hta", "cpl", "reg", "wsf"
}


class FileValidationError(Exception):
    """Raised when file validation fails."""
    def __init__(self, message: str, code: str = "VALIDATION_FAILED"):
        super().__init__(message)
        self.message = message
        self.code = code


class FileValidator:
    """Validates uploaded files to ensure safety, supported format, and size bounds."""

    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Strip dangerous path traversal characters and normalize filename."""
        if not filename or not isinstance(filename, str):
            return "unnamed_file"
        
        # Remove directory paths
        base_name = os.path.basename(filename.strip().replace("\\", "/"))
        # Remove dangerous shell characters
        clean_name = re.sub(r'[^\w\.\-\_]', '_', base_name)
        # Limit length
        if len(clean_name) > 200:
            name_part, ext = os.path.splitext(clean_name)
            clean_name = name_part[:190] + ext
        return clean_name or "unnamed_file"

    @classmethod
    def validate_file_metadata(
        cls,
        filename: str,
        declared_mime: Optional[str] = None,
        file_size_bytes: int = 0,
        max_size_mb: int = 50,
    ) -> Tuple[str, str, str]:
        """Validate filename, extension, and size limits.
        
        Returns:
            (clean_filename, file_type, canonical_mime)
        """
        clean_name = cls.sanitize_filename(filename)
        ext = os.path.splitext(clean_name)[1].lower().lstrip(".")

        if not ext:
            raise FileValidationError("File has no extension.", code="MISSING_EXTENSION")

        if ext in DISALLOWED_EXTENSIONS:
            raise FileValidationError(
                f"File extension '.{ext}' is disallowed for security reasons. Uploading executable/binary programs is prohibited.",
                code="DISALLOWED_EXTENSION",
            )

        if ext not in SUPPORTED_FILE_TYPES:
            allowed_list = ", ".join(sorted(SUPPORTED_FILE_TYPES.keys()))
            raise FileValidationError(
                f"Unsupported file format '.{ext}'. Supported formats: {allowed_list}.",
                code="UNSUPPORTED_FORMAT",
            )

        max_bytes = max_size_mb * 1024 * 1024
        if file_size_bytes > max_bytes:
            raise FileValidationError(
                f"File size ({file_size_bytes / (1024 * 1024):.2f} MB) exceeds maximum allowed size of {max_size_mb} MB.",
                code="FILE_TOO_LARGE",
            )

        file_type = "md" if ext == "markdown" else ext
        canonical_mime = SUPPORTED_FILE_TYPES.get(ext, declared_mime or "application/octet-stream")
        return clean_name, file_type, canonical_mime

    @classmethod
    def verify_file_content_signature(cls, header_bytes: bytes, file_type: str) -> None:
        """Verify initial magic bytes where applicable to detect extension spoofing."""
        if not header_bytes:
            return

        if file_type == "pdf":
            if not header_bytes.startswith(MAGIC_SIGNATURES["pdf"]):
                raise FileValidationError(
                    "Invalid PDF file signature. The file content does not match standard PDF structure.",
                    code="CORRUPT_OR_SPOOFED_FILE",
                )
        elif file_type in ("docx", "xlsx"):
            if not header_bytes.startswith(MAGIC_SIGNATURES["zip_pk"]):
                raise FileValidationError(
                    f"Invalid {file_type.upper()} file signature. Office XML documents must be valid ZIP packages.",
                    code="CORRUPT_OR_SPOOFED_FILE",
                )
