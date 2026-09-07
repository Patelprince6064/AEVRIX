"""Artifact quality verification system."""
import os
from typing import Any, Dict, List, Optional

from backend.app.artifacts.base import ArtifactFormat, ArtifactMetadata, ArtifactContent
from backend.app.core.logging import logger


class ArtifactVerifier:
    """Verifies artifact quality and content completeness."""

    async def verify(
        self,
        file_path: str,
        content: ArtifactContent,
        metadata: ArtifactMetadata,
        validation_result: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Verify artifact quality after generation and validation."""
        result = {
            "verified": True,
            "quality_score": 1.0,
            "checks": [],
            "issues": [],
        }

        # Check 1: File exists and is valid
        if not validation_result.get("valid", False):
            result["verified"] = False
            result["quality_score"] = 0.0
            result["issues"].append("File validation failed")
            result["checks"].append({"name": "file_valid", "passed": False})
            return result
        result["checks"].append({"name": "file_valid", "passed": True})

        # Check 2: File size reasonable
        size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        if size < 100:
            result["verified"] = False
            result["quality_score"] -= 0.5
            result["issues"].append("File suspiciously small")
            result["checks"].append({"name": "file_size", "passed": False})
        else:
            result["checks"].append({"name": "file_size", "passed": True})

        # Check 3: Title exists in metadata
        if content.title and metadata.title:
            result["checks"].append({"name": "title_present", "passed": True})
        else:
            result["quality_score"] -= 0.1
            result["checks"].append({"name": "title_present", "passed": False})
            result["issues"].append("Missing title")

        # Check 4: Content sections exist
        if content.sections:
            result["checks"].append({"name": "has_sections", "passed": True})
        else:
            result["quality_score"] -= 0.2
            result["checks"].append({"name": "has_sections", "passed": False})
            result["issues"].append("No content sections provided")

        # Check 5: Format-specific checks
        if metadata.format == ArtifactFormat.PDF:
            page_count = validation_result.get("page_count", 0)
            if page_count > 0:
                result["checks"].append({"name": "has_pages", "passed": True})
                metadata.page_count = page_count
            else:
                result["quality_score"] -= 0.3
                result["checks"].append({"name": "has_pages", "passed": False})

        elif metadata.format == ArtifactFormat.XLSX:
            sheet_count = validation_result.get("sheet_count", 0)
            if sheet_count > 0:
                result["checks"].append({"name": "has_sheets", "passed": True})
                metadata.sheet_count = sheet_count
            else:
                result["quality_score"] -= 0.3
                result["checks"].append({"name": "has_sheets", "passed": False})

        elif metadata.format == ArtifactFormat.PPTX:
            slide_count = validation_result.get("slide_count", 0)
            if slide_count > 0:
                result["checks"].append({"name": "has_slides", "passed": True})
                metadata.slide_count = slide_count
            else:
                result["quality_score"] -= 0.3
                result["checks"].append({"name": "has_slides", "passed": False})

        # Check 6: Sources referenced if requested
        if content.options.get("include_sources"):
            if content.sources:
                result["checks"].append({"name": "sources_included", "passed": True})
            else:
                result["quality_score"] -= 0.1
                result["checks"].append({"name": "sources_included", "passed": False})
                result["issues"].append("Sources requested but none provided")

        # Clamp score
        result["quality_score"] = max(0.0, min(1.0, result["quality_score"]))
        if result["quality_score"] < 0.5:
            result["verified"] = False

        return result
