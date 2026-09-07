"""Artifact file validation system."""
import os
from typing import Any, Dict, Optional

from backend.app.artifacts.base import ArtifactFormat, ArtifactMetadata
from backend.app.artifacts.pdf_generator import PDFGenerator
from backend.app.artifacts.docx_generator import DOCXGenerator
from backend.app.artifacts.xlsx_generator import XLSXGenerator
from backend.app.artifacts.pptx_generator import PPTXGenerator
from backend.app.artifacts.security import ArtifactSecurity
from backend.app.core.logging import logger


class ArtifactValidator:
    """Validates generated artifact files."""

    def __init__(self):
        self._generators = {
            ArtifactFormat.PDF: PDFGenerator(),
            ArtifactFormat.DOCX: DOCXGenerator(),
            ArtifactFormat.XLSX: XLSXGenerator(),
            ArtifactFormat.PPTX: PPTXGenerator(),
        }

    async def validate(self, file_path: str, format: ArtifactFormat) -> Dict[str, Any]:
        """Validate an artifact file."""
        result = {"valid": True, "errors": [], "warnings": [], "format": format.value}

        # Basic file checks
        safety = ArtifactSecurity.validate_file_safety(file_path)
        if not safety["safe"]:
            result["valid"] = False
            result["errors"].extend(safety["errors"])
            return result

        # Format-specific validation
        generator = self._generators.get(format)
        if not generator:
            result["valid"] = False
            result["errors"].append(f"Unsupported format: {format.value}")
            return result

        try:
            format_result = await generator.validate(file_path)
            if not format_result.get("valid", False):
                result["valid"] = False
                result["errors"].extend(format_result.get("errors", []))
            result["warnings"].extend(format_result.get("warnings", []))
            result.update({k: v for k, v in format_result.items() if k not in ("valid", "errors", "warnings")})
        except Exception as e:
            result["valid"] = False
            result["errors"].append(f"Validation exception: {str(e)}")
            logger.error("Artifact validation error: %s", e)

        return result
