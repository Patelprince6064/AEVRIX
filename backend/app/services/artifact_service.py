"""Artifact service for Phase 19 Document & Artifact Generation System."""
import asyncio
import hashlib
import json
import os
import tempfile
import uuid
from datetime import datetime, timezone, timedelta
from typing import Any, AsyncGenerator, Dict, List, Optional

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.artifacts.base import (
    ArtifactFormat, ArtifactStatus, ArtifactMetadata,
    ArtifactContent, DocumentSection, MIME_TYPES, EXTENSIONS,
)
from backend.app.artifacts.pdf_generator import PDFGenerator
from backend.app.artifacts.docx_generator import DOCXGenerator
from backend.app.artifacts.xlsx_generator import XLSXGenerator
from backend.app.artifacts.pptx_generator import PPTXGenerator
from backend.app.artifacts.validator import ArtifactValidator
from backend.app.artifacts.verifier import ArtifactVerifier
from backend.app.artifacts.storage import ArtifactStorage
from backend.app.artifacts.security import ArtifactSecurity
from backend.app.artifacts.templates import get_template, list_templates
from backend.app.core.config import get_settings
from backend.app.core.logging import logger


class ArtifactService:
    """Service for managing artifact generation, storage, and retrieval."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.storage = ArtifactStorage()
        self.validator = ArtifactValidator()
        self.verifier = ArtifactVerifier()
        self._generators = {
            ArtifactFormat.PDF: PDFGenerator(),
            ArtifactFormat.DOCX: DOCXGenerator(),
            ArtifactFormat.XLSX: XLSXGenerator(),
            ArtifactFormat.PPTX: PPTXGenerator(),
        }
        settings = get_settings()
        self.max_sizes = {
            ArtifactFormat.PDF: getattr(settings, "MAX_PDF_SIZE_MB", 20) * 1024 * 1024,
            ArtifactFormat.DOCX: getattr(settings, "MAX_DOCX_SIZE_MB", 20) * 1024 * 1024,
            ArtifactFormat.XLSX: getattr(settings, "MAX_XLSX_SIZE_MB", 20) * 1024 * 1024,
            ArtifactFormat.PPTX: getattr(settings, "MAX_PPTX_SIZE_MB", 50) * 1024 * 1024,
        }
        self.generation_timeout = getattr(settings, "MAX_GENERATION_TIME", 120)

    async def generate_artifact(
        self,
        user_id: str,
        request_data: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate an artifact from a request with idempotency."""
        format_str = request_data.get("format", "pdf").lower()
        try:
            fmt = ArtifactFormat(format_str)
        except ValueError:
            return {"error": f"Unsupported format: {format_str}"}

        title = request_data.get("title", "Untitled")
        filename = request_data.get("filename")
        if not filename:
            safe_name = ArtifactSecurity.sanitize_filename(title)
            filename = safe_name + EXTENSIONS[fmt]

        # Idempotency: compute content hash and check for existing artifact
        content_hash = self._compute_content_hash(request_data)
        existing = await self._find_existing_by_hash(user_id, content_hash)
        if existing:
            logger.info("Artifact idempotent hit: reusing %s for title='%s'", existing["id"], title)
            return {
                "metadata": existing,
                "validation": {"valid": True, "idempotent": True},
                "verification": {"verified": True, "idempotent": True},
                "idempotent": True,
            }

        artifact_id = str(uuid.uuid4())

        # Build content
        content = self._build_content(request_data)

        # Create metadata
        metadata = ArtifactMetadata(
            id=artifact_id,
            user_id=user_id,
            filename=filename,
            format=fmt,
            mime_type=MIME_TYPES[fmt],
            title=title,
            description=request_data.get("subtitle", ""),
            source=request_data.get("source", "manual"),
            sources=request_data.get("sources", []),
        )

        # Set expiration
        expires_hours = request_data.get("expires_in_hours")
        if expires_hours:
            metadata.expires_at = datetime.now(tz=timezone.utc) + timedelta(hours=expires_hours)

        # Generate to temp file
        generator = self._generators[fmt]
        tmp_dir = tempfile.mkdtemp()
        tmp_path = os.path.join(tmp_dir, filename)

        try:
            metadata.status = ArtifactStatus.GENERATING
            metadata = await asyncio.wait_for(
                generator.generate(content, tmp_path, metadata),
                timeout=self.generation_timeout,
            )

            # Validate
            validation_result = await self.validator.validate(tmp_path, fmt)

            # Verify
            verification_result = await self.verifier.verify(
                tmp_path, content, metadata, validation_result
            )

            if not validation_result.get("valid") or not verification_result.get("verified"):
                metadata.status = ArtifactStatus.FAILED
                return {
                    "metadata": metadata,
                    "validation": validation_result,
                    "verification": verification_result,
                    "error": "Validation or verification failed",
                }

            # Store
            stored_path = self.storage.store(user_id, artifact_id, tmp_path, filename)
            metadata.size_bytes = os.path.getsize(stored_path)
            metadata.checksum = content_hash
            metadata.status = ArtifactStatus.READY

            return {
                "metadata": metadata,
                "validation": validation_result,
                "verification": verification_result,
            }

        except asyncio.TimeoutError:
            metadata.status = ArtifactStatus.FAILED
            return {"metadata": metadata, "error": "Generation timed out"}
        except Exception as e:
            metadata.status = ArtifactStatus.FAILED
            logger.error("Artifact generation failed: %s", e)
            return {"metadata": metadata, "error": str(e)}
        finally:
            # Cleanup temp files
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                os.rmdir(tmp_dir)
            except OSError:
                pass

    def _build_content(self, data: Dict[str, Any]) -> ArtifactContent:
        """Build ArtifactContent from request data."""
        sections = []
        for sec_data in data.get("sections", []):
            sections.append(DocumentSection(
                title=sec_data.get("title", ""),
                content=sec_data.get("content", ""),
                level=sec_data.get("level", 1),
                tables=sec_data.get("tables", []),
                lists=sec_data.get("lists", []),
                list_type=sec_data.get("list_type", "bullet"),
            ))

        # If there's raw content but no sections, create a single section
        if data.get("content") and not sections:
            sections.append(DocumentSection(
                title="Content",
                content=data["content"],
                level=1,
            ))

        return ArtifactContent(
            title=data.get("title", ""),
            subtitle=data.get("subtitle", ""),
            author=data.get("author", ""),
            sections=sections,
            tables=data.get("tables", []) or [],
            sources=data.get("sources", []) or [],
            options=data.get("options") or {},
        )

    @staticmethod
    def _compute_content_hash(request_data: Dict[str, Any]) -> str:
        """Compute a stable content hash for idempotency checking."""
        key_parts = [
            request_data.get("format", ""),
            request_data.get("title", ""),
            request_data.get("subtitle", ""),
            json.dumps(request_data.get("sections", []), sort_keys=True, default=str),
            json.dumps(request_data.get("tables", []), sort_keys=True, default=str),
            json.dumps(request_data.get("sources", []), sort_keys=True, default=str),
        ]
        content_str = "|".join(key_parts)
        return hashlib.sha256(content_str.encode()).hexdigest()[:32]

    async def _find_existing_by_hash(
        self, user_id: str, content_hash: str
    ) -> Optional[ArtifactMetadata]:
        """Find an existing READY artifact with matching content hash."""
        from backend.app.db.models import ArtifactDB
        query = (
            select(ArtifactDB)
            .where(ArtifactDB.user_id == user_id)
            .where(ArtifactDB.status == ArtifactStatus.READY.value)
            .where(ArtifactDB.checksum == content_hash)
            .order_by(ArtifactDB.created_at.desc())
            .limit(1)
        )
        result = await self.session.execute(query)
        row = result.scalar_one_or_none()
        if not row:
            return None
        return ArtifactMetadata(
            id=row.id,
            user_id=row.user_id,
            filename=row.filename,
            format=ArtifactFormat(row.format),
            mime_type=row.mime_type,
            size_bytes=row.size_bytes or 0,
            status=ArtifactStatus.READY,
            title=row.title or "",
            description=row.description or "",
            checksum=row.checksum or "",
            page_count=row.page_count,
        )

    async def list_artifacts(
        self, user_id: str, limit: int = 50, offset: int = 0
    ) -> Dict[str, Any]:
        """List artifacts for a user."""
        from backend.app.db.models import ArtifactDB
        query = (
            select(ArtifactDB)
            .where(ArtifactDB.user_id == user_id)
            .where(ArtifactDB.status != ArtifactStatus.DELETED.value)
            .order_by(ArtifactDB.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(query)
        rows = result.scalars().all()

        # Count total
        from sqlalchemy import func
        count_query = (
            select(func.count())
            .select_from(ArtifactDB)
            .where(ArtifactDB.user_id == user_id)
            .where(ArtifactDB.status != ArtifactStatus.DELETED.value)
        )
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0

        items = [self._row_to_response(row) for row in rows]
        return {"items": items, "total": total}

    async def get_artifact(self, user_id: str, artifact_id: str) -> Optional[Dict[str, Any]]:
        """Get a single artifact by ID (with ownership check)."""
        from backend.app.db.models import ArtifactDB
        query = select(ArtifactDB).where(
            ArtifactDB.id == artifact_id,
            ArtifactDB.user_id == user_id,
        )
        result = await self.session.execute(query)
        row = result.scalar_one_or_none()
        if not row:
            return None
        return self._row_to_response(row)

    async def get_artifact_path(self, user_id: str, artifact_id: str) -> Optional[str]:
        """Get the file path for downloading an artifact."""
        from backend.app.db.models import ArtifactDB
        query = select(ArtifactDB).where(
            ArtifactDB.id == artifact_id,
            ArtifactDB.user_id == user_id,
            ArtifactDB.status == ArtifactStatus.READY.value,
        )
        result = await self.session.execute(query)
        row = result.scalar_one_or_none()
        if not row:
            return None
        return self.storage.get_path(user_id, row.id, row.filename)

    async def delete_artifact(self, user_id: str, artifact_id: str) -> bool:
        """Delete an artifact."""
        from backend.app.db.models import ArtifactDB
        query = select(ArtifactDB).where(
            ArtifactDB.id == artifact_id,
            ArtifactDB.user_id == user_id,
        )
        result = await self.session.execute(query)
        row = result.scalar_one_or_none()
        if not row:
            return False

        # Delete file
        self.storage.delete(user_id, row.id, row.filename)

        # Mark as deleted
        row.status = ArtifactStatus.DELETED.value
        row.updated_at = datetime.now(tz=timezone.utc)
        await self.session.commit()
        return True

    async def validate_artifact(self, user_id: str, artifact_id: str) -> Optional[Dict[str, Any]]:
        """Validate an existing artifact."""
        from backend.app.db.models import ArtifactDB
        query = select(ArtifactDB).where(
            ArtifactDB.id == artifact_id,
            ArtifactDB.user_id == user_id,
        )
        result = await self.session.execute(query)
        row = result.scalar_one_or_none()
        if not row:
            return None

        path = self.storage.get_path(user_id, row.id, row.filename)
        if not path:
            return {"valid": False, "errors": ["File not found on disk"]}

        fmt = ArtifactFormat(row.format)
        return await self.validator.validate(path, fmt)

    async def stream_generation_events(
        self, user_id: str, request_data: Dict[str, Any]
    ) -> AsyncGenerator[str, None]:
        """Stream artifact generation progress via SSE."""
        format_str = request_data.get("format", "pdf")
        title = request_data.get("title", "Untitled")

        # Started
        yield self._sse_event("artifact_generation_started", {
            "format": format_str,
            "title": title,
        })

        # Content prepared
        yield self._sse_event("artifact_content_prepared", {
            "sections": len(request_data.get("sections", [])),
            "tables": len(request_data.get("tables", [])),
        })

        # Generating
        yield self._sse_event("artifact_generation_progress", {
            "status": "generating",
            "format": format_str,
        })

        # Generate
        result = await self.generate_artifact(user_id, request_data)

        if result.get("error"):
            yield self._sse_event("artifact_failed", {
                "error": result["error"],
            })
        else:
            # Validation
            yield self._sse_event("artifact_validation_started", {})
            yield self._sse_event("artifact_validation_completed", {
                "valid": result.get("validation", {}).get("valid", False),
            })

            # Verification
            yield self._sse_event("artifact_verification_started", {})
            yield self._sse_event("artifact_verification_completed", {
                "verified": result.get("verification", {}).get("verified", False),
                "quality_score": result.get("verification", {}).get("quality_score", 0),
            })

            # Ready
            yield self._sse_event("artifact_ready", {
                "artifact": result["metadata"].to_dict(),
            })

        yield self._sse_event("done", {})

    def _sse_event(self, event_type: str, data: Dict[str, Any]) -> str:
        """Format an SSE event."""
        payload = {"type": event_type, **data}
        return f"data: {json.dumps(payload)}\n\n"

    def _row_to_response(self, row) -> Dict[str, Any]:
        """Convert a database row to an artifact response dict."""
        return {
            "id": row.id,
            "user_id": row.user_id,
            "filename": row.filename,
            "format": row.format,
            "mime_type": row.mime_type,
            "size_bytes": row.size_bytes,
            "status": row.status,
            "title": row.title,
            "description": row.description or "",
            "source": row.source or "manual",
            "sources": json.loads(row.sources_json) if row.sources_json else [],
            "checksum": row.checksum or "",
            "page_count": row.page_count,
            "sheet_count": row.sheet_count,
            "slide_count": row.slide_count,
            "metadata_json": json.loads(row.metadata_json) if row.metadata_json else {},
            "created_at": row.created_at.isoformat() if row.created_at else "",
            "updated_at": row.updated_at.isoformat() if row.updated_at else "",
            "expires_at": row.expires_at.isoformat() if row.expires_at else None,
        }
