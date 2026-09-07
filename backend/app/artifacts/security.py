"""Security utilities for artifact generation: filename sanitization, path traversal protection, formula injection prevention."""
import os
import re
import hashlib
from typing import Optional


class ArtifactSecurity:
    """Security controls for artifact generation."""

    MAX_FILENAME_LENGTH = 200
    DANGEROUS_FORMULA_PREFIXES = ("=", "+", "-", "@")
    CONTROL_CHAR_pattern = re.compile(r"[\x00-\x1f\x7f-\x9f]")

    @staticmethod
    def sanitize_filename(filename: str, max_length: int = 200) -> str:
        """Sanitize a filename to prevent path traversal and injection attacks."""
        if not filename:
            return "untitled"

        # Remove control characters
        name = ArtifactSecurity.CONTROL_CHAR_pattern.sub("", filename)

        # Remove path traversal sequences
        name = name.replace("../", "").replace("..\\", "")
        name = name.replace("./", "").replace(".\\", "")

        # Remove null bytes
        name = name.replace("\x00", "")

        # Extract just the basename (no directory components)
        name = os.path.basename(name)

        # Remove or replace unsafe characters
        name = re.sub(r'[<>:"/\\|?*]', "_", name)

        # Collapse multiple underscores/spaces
        name = re.sub(r"[_\s]+", "_", name).strip("_ ")

        # Enforce length limit
        if len(name) > max_length:
            name = name[:max_length].rstrip("_ ")

        return name or "untitled"

    @staticmethod
    def validate_path(base_dir: str, target_path: str) -> bool:
        """Ensure target_path resolves within base_dir (no path traversal)."""
        try:
            base = os.path.realpath(base_dir)
            target = os.path.realpath(os.path.join(base_dir, target_path))
            return target.startswith(base + os.sep) or target == base
        except (ValueError, OSError):
            return False

    @staticmethod
    def sanitize_for_xlsx(value: str) -> str:
        """Sanitize user input for XLSX cells to prevent formula injection."""
        if not isinstance(value, str):
            return value

        stripped = value.strip()
        if stripped and stripped[0] in ArtifactSecurity.DANGEROUS_FORMULA_PREFIXES:
            # Prefix with a single quote to force text interpretation
            return "'" + value
        return value

    @staticmethod
    def compute_checksum(file_path: str) -> str:
        """Compute SHA256 checksum of a file."""
        sha256 = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    sha256.update(chunk)
            return sha256.hexdigest()
        except OSError:
            return ""

    @staticmethod
    def validate_file_safety(file_path: str, max_size_bytes: int = 50 * 1024 * 1024) -> dict:
        """Basic file safety validation."""
        result = {"safe": True, "errors": []}

        if not os.path.exists(file_path):
            result["safe"] = False
            result["errors"].append("File does not exist")
            return result

        size = os.path.getsize(file_path)
        if size == 0:
            result["safe"] = False
            result["errors"].append("File is empty")
            return result

        if size > max_size_bytes:
            result["safe"] = False
            result["errors"].append(f"File exceeds maximum size ({size} > {max_size_bytes})")
            return result

        return result

    @staticmethod
    def generate_safe_filename(title: str, format_ext: str) -> str:
        """Generate a safe filename from a title and extension."""
        safe = ArtifactSecurity.sanitize_filename(title)
        if not format_ext.startswith("."):
            format_ext = "." + format_ext
        return safe + format_ext
