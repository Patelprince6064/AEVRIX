"""Generate Document Tool for AEVRIX Agent - enables chat-based artifact generation."""
import os
import re
import json
import hashlib
import asyncio
from typing import Any, Dict, Optional

from agent.tools.base import BaseTool, ToolCategory, ToolPermissionLevel
from agent.tools.schema import ParameterSchema, ParameterType, ToolSchema
from agent.tools.context import ToolContext
from agent.tools.result import ToolResult


class GenerateDocumentTool(BaseTool):
    """Generates professional documents (PDF, DOCX, XLSX, PPTX) from content or templates."""

    def __init__(self):
        super().__init__(
            name="generate_document",
            description=(
                "Generate a professional document artifact in PDF, DOCX, XLSX, or PPTX format. "
                "Provide a title, format, and content sections. Can use templates for common "
                "document types like reports, presentations, and data analysis."
            ),
            category=ToolCategory.DATA,
            permission_level=ToolPermissionLevel.SAFE,
        )

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters={
                "format": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Output format: pdf, docx, xlsx, pptx.",
                    required=True,
                    enum=["pdf", "docx", "xlsx", "pptx"],
                ),
                "title": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Document title.",
                    required=True,
                ),
                "subtitle": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Optional subtitle.",
                    required=False,
                ),
                "content": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Plain text content for the document body.",
                    required=False,
                ),
                "sections_json": ParameterSchema(
                    type=ParameterType.STRING,
                    description=(
                        'JSON array of sections. Each section: '
                        '{"title": "Section Title", "content": "Section text", "level": 1, '
                        '"tables": [[["H1","H2"],["A","B"]]], "lists": [["item1","item2"]], '
                        '"list_type": "bullet"|"numbered"}'
                    ),
                    required=False,
                ),
                "tables_json": ParameterSchema(
                    type=ParameterType.STRING,
                    description='JSON array of top-level tables: [[["Header1","Header2"],["Val1","Val2"]]]',
                    required=False,
                ),
                "sources_json": ParameterSchema(
                    type=ParameterType.STRING,
                    description='JSON array of source references: [{"title":"Source Title","url":"https://..."}]',
                    required=False,
                ),
                "template_id": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Optional template ID: report, research_report, project_report, technical_documentation, presentation, data_analysis, resume, invoice.",
                    required=False,
                ),
                "include_toc": ParameterSchema(
                    type=ParameterType.BOOLEAN,
                    description="Include table of contents (PDF/DOCX). Default: false.",
                    required=False,
                    default=False,
                ),
                "include_sources": ParameterSchema(
                    type=ParameterType.BOOLEAN,
                    description="Include source citations in the document. Default: false.",
                    required=False,
                    default=False,
                ),
                "filename": ParameterSchema(
                    type=ParameterType.STRING,
                    description="Custom output filename (without extension). If not set, derived from title.",
                    required=False,
                ),
            },
        )

    @staticmethod
    def _repair_json(raw: str) -> Optional[list]:
        """Attempt to repair common JSON issues in LLM output.

        Handles: trailing commas, single quotes, unescaped newlines in strings,
        JavaScript-style comments, bare strings, leading/trailing garbage.
        Returns parsed list/dict on success, None on failure.
        """
        if not raw or not isinstance(raw, str):
            return None

        text = raw.strip()

        # Strip markdown code fences
        if text.startswith("```"):
            lines = text.split("\n")
            if lines[-1].strip() == "```":
                lines = lines[1:-1]
            elif lines[0].strip().startswith("```"):
                lines = lines[1:]
            text = "\n".join(lines).strip()

        # If already valid, return directly
        try:
            result = json.loads(text)
            return result
        except (json.JSONDecodeError, TypeError):
            pass

        # Remove JavaScript-style comments
        text = re.sub(r'//.*?$', '', text, flags=re.MULTILINE)
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)

        # Replace single quotes with double quotes (simple heuristic)
        single_quoted = text.replace("'", '"')
        try:
            result = json.loads(single_quoted)
            return result
        except (json.JSONDecodeError, TypeError):
            pass

        # Remove trailing commas before ] or }
        cleaned = re.sub(r',\s*([}\]])', r'\1', text)
        try:
            result = json.loads(cleaned)
            return result
        except (json.JSONDecodeError, TypeError):
            pass

        # Try fixing unescaped newlines inside string values
        def fix_newlines_in_strings(match):
            s = match.group(0)
            s = s.replace('\n', '\\n').replace('\r', '\\r').replace('\t', '\\t')
            return s

        cleaned2 = re.sub(r'"[^"]*"', fix_newlines_in_strings, text, flags=re.DOTALL)
        cleaned2 = re.sub(r',\s*([}\]])', r'\1', cleaned2)
        try:
            result = json.loads(cleaned2)
            return result
        except (json.JSONDecodeError, TypeError):
            pass

        return None

    def _find_existing_artifact(self, user_id: str, title: str, fmt: str) -> Optional[Dict[str, Any]]:
        """Check for an existing artifact with same title+format+user (idempotency)."""
        try:
            from backend.app.artifacts.storage import ArtifactStorage
            storage = ArtifactStorage()
            files = storage.list_user_artifacts(user_id)
            from backend.app.artifacts.base import EXTENSIONS, ArtifactFormat
            ext = EXTENSIONS.get(ArtifactFormat(fmt), f".{fmt}")
            safe_title = title.lower().replace(" ", "_").replace("-", "_")
            for fname in files:
                if fname.endswith(ext):
                    fname_lower = fname.lower()
                    if safe_title[:20] in fname_lower or fname_lower.startswith(safe_title[:20]):
                        artifact_id = fname.split("_", 1)[0]
                        fpath = os.path.join(storage._user_dir(user_id), fname)
                        return {
                            "artifact_id": artifact_id,
                            "filename": fname,
                            "size_bytes": os.path.getsize(fpath) if os.path.exists(fpath) else 0,
                        }
        except Exception:
            pass
        return None

    async def execute(self, arguments: Dict[str, Any], context: Optional[ToolContext] = None) -> ToolResult:
        fmt = arguments.get("format", "pdf").lower()
        title = arguments.get("title", "").strip()
        if not title:
            return ToolResult.error_result(
                tool_name=self.name,
                error="Title is required.",
            )

        if fmt not in ("pdf", "docx", "xlsx", "pptx"):
            return ToolResult.error_result(
                tool_name=self.name,
                error=f"Unsupported format: {fmt}. Must be pdf, docx, xlsx, or pptx.",
            )

        user_id = context.user_id if context else "default_user"

        # Idempotency: check for existing artifact with same title+format+user
        existing = self._find_existing_artifact(user_id, title, fmt)
        if existing:
            # Ensure DB record exists for disk artifact (may have been created before DB persistence was added)
            try:
                import json as _json
                from backend.app.db.database import AsyncSessionLocal
                from backend.app.db.models import ArtifactDB
                from sqlalchemy import select as _select
                async with AsyncSessionLocal() as session:
                    q = _select(ArtifactDB).where(ArtifactDB.id == existing["artifact_id"])
                    res = await session.execute(q)
                    if not res.scalar_one_or_none():
                        from backend.app.artifacts.base import ArtifactFormat, ArtifactStatus, MIME_TYPES
                        fmt_enum = ArtifactFormat(fmt)
                        db_record = ArtifactDB(
                            id=existing["artifact_id"],
                            user_id=user_id,
                            filename=existing["filename"],
                            format=fmt_enum.value,
                            mime_type=MIME_TYPES.get(fmt_enum, "application/octet-stream"),
                            size_bytes=existing.get("size_bytes", 0),
                            status=ArtifactStatus.READY.value,
                            title=title,
                            description="",
                            source="chat",
                            sources_json="[]",
                            checksum="",
                        )
                        session.add(db_record)
                        await session.commit()
            except Exception:
                pass

            return ToolResult.success_result(
                tool_name=self.name,
                output={
                    "artifact_id": existing["artifact_id"],
                    "filename": existing["filename"],
                    "format": fmt,
                    "title": title,
                    "size_bytes": existing.get("size_bytes", 0),
                    "status": "ready",
                    "message": f"Existing {fmt.upper()} document '{title}' reused (idempotent).",
                    "idempotent": True,
                },
            )

        # Build request data
        request_data: Dict[str, Any] = {
            "format": fmt,
            "title": title,
            "subtitle": arguments.get("subtitle", ""),
            "source": "chat",
            "options": {
                "include_toc": arguments.get("include_toc", False),
                "include_sources": arguments.get("include_sources", False),
            },
        }

        if arguments.get("filename"):
            request_data["filename"] = arguments["filename"]

        # Parse sections with repair
        sections_json = arguments.get("sections_json")
        if sections_json:
            repaired = self._repair_json(sections_json)
            if repaired is not None:
                request_data["sections"] = repaired
            else:
                return ToolResult.error_result(
                    tool_name=self.name,
                    error="Invalid sections_json format. Must be valid JSON array of section objects.",
                )
        elif arguments.get("content"):
            request_data["sections"] = [
                {"title": "Content", "content": arguments["content"], "level": 1}
            ]

        # Parse top-level tables with repair
        tables_json = arguments.get("tables_json")
        if tables_json:
            repaired = self._repair_json(tables_json)
            if repaired is not None:
                request_data["tables"] = repaired
            else:
                return ToolResult.error_result(
                    tool_name=self.name,
                    error="Invalid tables_json format. Must be valid JSON.",
                )

        # Parse sources with repair
        sources_json = arguments.get("sources_json")
        if sources_json:
            repaired = self._repair_json(sources_json)
            if repaired is not None:
                request_data["sources"] = repaired
            else:
                return ToolResult.error_result(
                    tool_name=self.name,
                    error="Invalid sources_json format. Must be valid JSON.",
                )

        # Use template if specified
        template_id = arguments.get("template_id")
        if template_id:
            request_data["template_id"] = template_id

        # Generate via ArtifactService
        try:
            from backend.app.artifacts.base import ArtifactFormat, ArtifactStatus, ArtifactMetadata, ArtifactContent, DocumentSection, MIME_TYPES, EXTENSIONS
            from backend.app.artifacts.pdf_generator import PDFGenerator
            from backend.app.artifacts.docx_generator import DOCXGenerator
            from backend.app.artifacts.xlsx_generator import XLSXGenerator
            from backend.app.artifacts.pptx_generator import PPTXGenerator
            from backend.app.artifacts.validator import ArtifactValidator
            from backend.app.artifacts.verifier import ArtifactVerifier
            from backend.app.artifacts.storage import ArtifactStorage
            from backend.app.artifacts.security import ArtifactSecurity

            fmt_enum = ArtifactFormat(fmt)
            safe_name = ArtifactSecurity.sanitize_filename(title)
            filename = request_data.get("filename") or (safe_name + EXTENSIONS[fmt_enum])

            artifact_id = __import__("uuid").uuid4().hex
            user_id = context.user_id if context else "default_user"

            metadata = ArtifactMetadata(
                id=artifact_id,
                user_id=user_id,
                filename=filename,
                format=fmt_enum,
                mime_type=MIME_TYPES[fmt_enum],
                title=title,
                description=request_data.get("subtitle", ""),
                source="chat",
                sources=request_data.get("sources", []),
            )

            # Build content
            sections = []
            for sec_data in request_data.get("sections", []):
                sections.append(DocumentSection(
                    title=sec_data.get("title", ""),
                    content=sec_data.get("content", ""),
                    level=sec_data.get("level", 1),
                    tables=sec_data.get("tables", []),
                    lists=sec_data.get("lists", []),
                    list_type=sec_data.get("list_type", "bullet"),
                ))

            content = ArtifactContent(
                title=title,
                subtitle=request_data.get("subtitle", ""),
                sections=sections,
                tables=request_data.get("tables", []),
                sources=request_data.get("sources", []),
                options=request_data.get("options", {}),
            )

            # Generate to temp file
            import tempfile
            tmp_dir = tempfile.mkdtemp()
            tmp_path = os.path.join(tmp_dir, filename)

            generators = {
                ArtifactFormat.PDF: PDFGenerator,
                ArtifactFormat.DOCX: DOCXGenerator,
                ArtifactFormat.XLSX: XLSXGenerator,
                ArtifactFormat.PPTX: PPTXGenerator,
            }
            generator = generators[fmt_enum]()
            metadata = await asyncio.wait_for(
                generator.generate(content, tmp_path, metadata),
                timeout=120,
            )

            # Validate
            validator = ArtifactValidator()
            validation = await validator.validate(tmp_path, fmt_enum)

            # Verify
            verifier = ArtifactVerifier()
            verification = await verifier.verify(tmp_path, content, metadata, validation)

            if not validation.get("valid") or not verification.get("verified"):
                return ToolResult.error_result(
                    tool_name=self.name,
                    error=f"Generated file failed validation or verification.",
                )

            # Store
            storage = ArtifactStorage()
            stored_path = storage.store(user_id, artifact_id, tmp_path, filename)
            metadata.size_bytes = os.path.getsize(stored_path)
            metadata.checksum = ArtifactSecurity.compute_checksum(stored_path)
            metadata.status = ArtifactStatus.READY

            # Persist to database so download endpoint can find it
            try:
                import json as _json
                from backend.app.db.database import AsyncSessionLocal
                from backend.app.db.models import ArtifactDB
                async with AsyncSessionLocal() as session:
                    artifact_db = ArtifactDB(
                        id=artifact_id,
                        user_id=user_id,
                        filename=filename,
                        format=fmt_enum.value,
                        mime_type=metadata.mime_type,
                        size_bytes=metadata.size_bytes,
                        status=ArtifactStatus.READY.value,
                        title=title,
                        description=request_data.get("subtitle", ""),
                        source="chat",
                        sources_json=_json.dumps(request_data.get("sources", [])),
                        checksum=metadata.checksum,
                        page_count=metadata.page_count,
                        sheet_count=metadata.sheet_count,
                        slide_count=metadata.slide_count,
                        metadata_json=_json.dumps({}),
                    )
                    session.add(artifact_db)
                    await session.commit()
            except Exception as db_err:
                from backend.app.core.logging import logger
                logger.warning("Failed to persist artifact DB record: %s", db_err)

            # Cleanup temp
            try:
                os.remove(tmp_path)
                os.rmdir(tmp_dir)
            except OSError:
                pass

            return ToolResult.success_result(
                tool_name=self.name,
                output={
                    "artifact_id": artifact_id,
                    "filename": filename,
                    "format": fmt,
                    "title": title,
                    "size_bytes": metadata.size_bytes,
                    "status": "ready",
                    "message": f"Your {fmt.upper()} document '{title}' has been generated successfully.",
                    "validation": validation,
                    "verification_score": verification.get("quality_score", 0),
                },
            )

        except asyncio.TimeoutError:
            return ToolResult.error_result(
                tool_name=self.name,
                error="Document generation timed out.",
            )
        except Exception as e:
            return ToolResult.error_result(
                tool_name=self.name,
                error=f"Document generation failed: {str(e)}",
            )
