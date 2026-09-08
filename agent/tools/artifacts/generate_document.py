"""Generate Document Tool for AEVRIX Agent - enables chat-based artifact generation."""
import os
import json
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

        # Parse sections
        sections_json = arguments.get("sections_json")
        if sections_json:
            try:
                sections = json.loads(sections_json) if isinstance(sections_json, str) else sections_json
                request_data["sections"] = sections
            except (json.JSONDecodeError, TypeError):
                return ToolResult.error_result(
                    tool_name=self.name,
                    error="Invalid sections_json format. Must be valid JSON.",
                )
        elif arguments.get("content"):
            request_data["sections"] = [
                {"title": "Content", "content": arguments["content"], "level": 1}
            ]

        # Parse top-level tables
        tables_json = arguments.get("tables_json")
        if tables_json:
            try:
                tables = json.loads(tables_json) if isinstance(tables_json, str) else tables_json
                request_data["tables"] = tables
            except (json.JSONDecodeError, TypeError):
                return ToolResult.error_result(
                    tool_name=self.name,
                    error="Invalid tables_json format. Must be valid JSON.",
                )

        # Parse sources
        sources_json = arguments.get("sources_json")
        if sources_json:
            try:
                sources = json.loads(sources_json) if isinstance(sources_json, str) else sources_json
                request_data["sources"] = sources
            except (json.JSONDecodeError, TypeError):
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
