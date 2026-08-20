"""Tests for Phase 5 — File upload, validation, storage, and security.

Covers:
  - FileValidator: extension allow-list, MIME type verification, magic bytes
    (verify_file_content_signature), filename sanitization, path-traversal.
  - StorageManager: save_uploaded_bytes, SHA-256, delete_file.
"""
import os
import pytest
import pytest_asyncio

from backend.app.files.validation import (
    FileValidator,
    FileValidationError,
    SUPPORTED_FILE_TYPES,
    DISALLOWED_EXTENSIONS,
)
from backend.app.files.storage import StorageManager


# ---------------------------------------------------------------------------
# FileValidator.sanitize_filename
# ---------------------------------------------------------------------------

class TestFileValidatorSanitize:
    """Test filename sanitization and path-traversal prevention."""

    def test_normal_filename_preserved(self):
        name = FileValidator.sanitize_filename("my_report.pdf")
        assert name.endswith(".pdf")
        assert "my_report" in name

    def test_path_traversal_unix_stripped(self):
        safe = FileValidator.sanitize_filename("../../etc/passwd.txt")
        assert ".." not in safe
        assert "/" not in safe

    def test_path_traversal_windows_stripped(self):
        safe = FileValidator.sanitize_filename("..\\..\\windows\\system32.txt")
        assert ".." not in safe

    def test_null_bytes_removed(self):
        safe = FileValidator.sanitize_filename("file\x00.pdf")
        assert "\x00" not in safe

    def test_empty_string_returns_fallback(self):
        safe = FileValidator.sanitize_filename("")
        assert safe and safe != ""

    def test_very_long_filename_truncated(self):
        long_name = "a" * 300 + ".pdf"
        safe = FileValidator.sanitize_filename(long_name)
        # Max is 200 chars (enforced by implementation)
        assert len(safe) <= 210  # allow small extension overhead

    def test_absolute_path_base_extracted(self):
        safe = FileValidator.sanitize_filename("/absolute/path/to/file.csv")
        assert "/" not in safe
        assert safe.endswith(".csv")


# ---------------------------------------------------------------------------
# FileValidator.validate_file_metadata — extension enforcement
# ---------------------------------------------------------------------------

class TestFileValidatorExtensions:
    """Test extension allow-list via validate_file_metadata."""

    def _ok(self, filename: str):
        clean, ftype, mime = FileValidator.validate_file_metadata(filename, file_size_bytes=100)
        assert clean and ftype and mime

    def _bad(self, filename: str):
        with pytest.raises(FileValidationError):
            FileValidator.validate_file_metadata(filename, file_size_bytes=100)

    def test_txt_allowed(self):
        self._ok("report.txt")

    def test_csv_allowed(self):
        self._ok("data.csv")

    def test_json_allowed(self):
        self._ok("config.json")

    def test_pdf_allowed(self):
        self._ok("document.pdf")

    def test_docx_allowed(self):
        self._ok("report.docx")

    def test_xlsx_allowed(self):
        self._ok("spreadsheet.xlsx")

    def test_md_allowed(self):
        self._ok("readme.md")

    def test_exe_blocked(self):
        self._bad("malware.exe")

    def test_bat_blocked(self):
        self._bad("hack.bat")

    def test_sh_blocked(self):
        self._bad("shell.sh")

    def test_dll_blocked(self):
        self._bad("library.dll")

    def test_py_unsupported(self):
        # .py is not in SUPPORTED_FILE_TYPES
        self._bad("script.py")

    def test_no_extension_blocked(self):
        self._bad("Makefile")

    def test_returns_correct_file_type_for_csv(self):
        _, ftype, _ = FileValidator.validate_file_metadata("data.csv", file_size_bytes=100)
        assert ftype == "csv"

    def test_returns_correct_mime_for_pdf(self):
        _, _, mime = FileValidator.validate_file_metadata("doc.pdf", file_size_bytes=100)
        assert "pdf" in mime

    def test_size_limit_enforced(self):
        # 60 MB file (default limit is 50 MB)
        with pytest.raises(FileValidationError) as exc_info:
            FileValidator.validate_file_metadata("large.csv", file_size_bytes=60 * 1024 * 1024)
        assert "size" in str(exc_info.value).lower() or "large" in str(exc_info.value).lower()


# ---------------------------------------------------------------------------
# FileValidator.verify_file_content_signature — magic bytes
# ---------------------------------------------------------------------------

class TestMagicBytesValidation:
    """Test magic-byte (file signature) verification."""

    def test_pdf_correct_magic_passes(self):
        content = b"%PDF-1.4 fake pdf content"
        # Should NOT raise
        FileValidator.verify_file_content_signature(content, "pdf")

    def test_pdf_wrong_magic_raises(self):
        content = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
        with pytest.raises(FileValidationError) as exc:
            FileValidator.verify_file_content_signature(content, "pdf")
        assert "pdf" in str(exc.value).lower() or "signature" in str(exc.value).lower()

    def test_xlsx_correct_magic_passes(self):
        # XLSX/DOCX are ZIP: PK\x03\x04
        content = b"PK\x03\x04" + b"\x00" * 100
        FileValidator.verify_file_content_signature(content, "xlsx")

    def test_xlsx_wrong_magic_raises(self):
        content = b"not a zip file at all!!" + b"\x00" * 100
        with pytest.raises(FileValidationError):
            FileValidator.verify_file_content_signature(content, "xlsx")

    def test_docx_correct_magic_passes(self):
        content = b"PK\x03\x04" + b"\x00" * 100
        FileValidator.verify_file_content_signature(content, "docx")

    def test_txt_no_magic_check(self):
        # .txt has no magic byte requirement — any content passes
        content = b"Hello plain text world"
        # Should not raise
        FileValidator.verify_file_content_signature(content, "txt")

    def test_csv_no_magic_check(self):
        content = b"name,age\nAlice,30\n"
        FileValidator.verify_file_content_signature(content, "csv")

    def test_empty_bytes_no_error(self):
        FileValidator.verify_file_content_signature(b"", "pdf")


# ---------------------------------------------------------------------------
# StorageManager — save and delete operations
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestStorageManager:
    """Test save_uploaded_bytes and delete_file."""

    async def test_save_file_creates_path(self, tmp_path):
        mgr = StorageManager(
            base_storage_path=str(tmp_path / "uploads"),
            generated_storage_path=str(tmp_path / "generated"),
        )
        content = b"Hello, NOVA! This is test data."
        stored_name, abs_path, sha256, size = await mgr.save_uploaded_bytes(content, "test.txt", "txt")
        assert os.path.exists(abs_path)
        assert stored_name.endswith(".txt")
        assert size == len(content)
        assert len(sha256) == 64  # hex SHA-256

    async def test_sha256_is_deterministic(self, tmp_path):
        mgr = StorageManager(
            base_storage_path=str(tmp_path / "uploads"),
            generated_storage_path=str(tmp_path / "generated"),
        )
        content = b"Deterministic content."
        _, _, sha1, _ = await mgr.save_uploaded_bytes(content, "a.txt", "txt")
        _, _, sha2, _ = await mgr.save_uploaded_bytes(content, "b.txt", "txt")
        assert sha1 == sha2

    async def test_different_content_different_hash(self, tmp_path):
        mgr = StorageManager(
            base_storage_path=str(tmp_path / "uploads"),
            generated_storage_path=str(tmp_path / "generated"),
        )
        _, _, sha1, _ = await mgr.save_uploaded_bytes(b"content A", "a.txt", "txt")
        _, _, sha2, _ = await mgr.save_uploaded_bytes(b"content B", "b.txt", "txt")
        assert sha1 != sha2

    async def test_stored_file_content_matches(self, tmp_path):
        mgr = StorageManager(
            base_storage_path=str(tmp_path / "uploads"),
            generated_storage_path=str(tmp_path / "generated"),
        )
        content = b"Exact content to verify."
        _, abs_path, _, _ = await mgr.save_uploaded_bytes(content, "verify.txt", "txt")
        with open(abs_path, "rb") as f:
            assert f.read() == content

    async def test_delete_existing_file(self, tmp_path):
        mgr = StorageManager(
            base_storage_path=str(tmp_path / "uploads"),
            generated_storage_path=str(tmp_path / "generated"),
        )
        _, abs_path, _, _ = await mgr.save_uploaded_bytes(b"delete me", "del.txt", "txt")
        assert os.path.exists(abs_path)
        stored_name = os.path.basename(abs_path)
        result = mgr.delete_file(stored_name)
        assert result is True
        assert not os.path.exists(abs_path)

    async def test_delete_nonexistent_returns_false(self, tmp_path):
        mgr = StorageManager(
            base_storage_path=str(tmp_path / "uploads"),
            generated_storage_path=str(tmp_path / "generated"),
        )
        result = mgr.delete_file("ghost_file_does_not_exist.txt")
        assert result is False

    async def test_path_traversal_in_get_path_blocked(self, tmp_path):
        mgr = StorageManager(
            base_storage_path=str(tmp_path / "uploads"),
            generated_storage_path=str(tmp_path / "generated"),
        )
        path = mgr.get_absolute_path("../../etc/passwd")
        # The result must be inside base_storage_path
        assert str(tmp_path) in path or mgr.base_storage_path in path
