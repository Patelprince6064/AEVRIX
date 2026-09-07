"""Phase 19: Document & Artifact Generation System - Comprehensive Tests."""
import asyncio
import os
import sys
import tempfile
import json
import pytest

# Ensure project root is in path
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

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


# ============================================================
# TEST 1: PDF Generation
# ============================================================
class TestPDFGeneration:
    def setup_method(self):
        self.generator = PDFGenerator()
        self.tmp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_generate_basic_pdf(self):
        output_path = os.path.join(self.tmp_dir, "test.pdf")
        content = ArtifactContent(
            title="Test PDF Document",
            subtitle="A test document",
            author="AEVRIX Test",
            sections=[
                DocumentSection(title="Introduction", content="This is a test document.", level=1),
                DocumentSection(title="Body", content="Main content goes here.", level=1),
            ],
        )
        metadata = await self.generator.generate(content, output_path)
        assert os.path.exists(output_path)
        assert os.path.getsize(output_path) > 0
        assert metadata.format == ArtifactFormat.PDF

    @pytest.mark.asyncio
    async def test_pdf_has_valid_header(self):
        output_path = os.path.join(self.tmp_dir, "header.pdf")
        content = ArtifactContent(title="Header Test", sections=[])
        await self.generator.generate(content, output_path)
        with open(output_path, "rb") as f:
            header = f.read(5)
        assert header == b"%PDF-"

    @pytest.mark.asyncio
    async def test_validate_pdf(self):
        output_path = os.path.join(self.tmp_dir, "validate.pdf")
        content = ArtifactContent(title="Validate Test", sections=[
            DocumentSection(title="Section 1", content="Content.", level=1),
        ])
        await self.generator.generate(content, output_path)
        result = await self.generator.validate(output_path)
        assert result["valid"] is True
        assert "page_count" in result

    @pytest.mark.asyncio
    async def test_generate_with_tables(self):
        output_path = os.path.join(self.tmp_dir, "tables.pdf")
        content = ArtifactContent(
            title="Tables Test",
            tables=[[["Name", "Value"], ["A", "1"], ["B", "2"]]],
        )
        await self.generator.generate(content, output_path)
        assert os.path.exists(output_path)

    @pytest.mark.asyncio
    async def test_generate_with_sources(self):
        output_path = os.path.join(self.tmp_dir, "sources.pdf")
        content = ArtifactContent(
            title="Sources Test",
            sections=[DocumentSection(title="Content", content="Text.", level=1)],
            sources=[{"title": "Source 1", "url": "https://example.com"}],
            options={"include_sources": True},
        )
        await self.generator.generate(content, output_path)
        assert os.path.exists(output_path)


# ============================================================
# TEST 2: DOCX Generation
# ============================================================
class TestDOCXGeneration:
    def setup_method(self):
        self.generator = DOCXGenerator()
        self.tmp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_generate_basic_docx(self):
        output_path = os.path.join(self.tmp_dir, "test.docx")
        content = ArtifactContent(
            title="Test DOCX Document",
            subtitle="Subtitle",
            sections=[
                DocumentSection(title="Heading 1", content="Paragraph content.", level=1),
            ],
        )
        metadata = await self.generator.generate(content, output_path)
        assert os.path.exists(output_path)
        assert metadata.format == ArtifactFormat.DOCX

    @pytest.mark.asyncio
    async def test_validate_docx(self):
        output_path = os.path.join(self.tmp_dir, "validate.docx")
        content = ArtifactContent(
            title="Validate DOCX",
            sections=[DocumentSection(title="Section", content="Content.", level=1)],
        )
        await self.generator.generate(content, output_path)
        result = await self.generator.validate(output_path)
        assert result["valid"] is True

    @pytest.mark.asyncio
    async def test_docx_is_valid_zip(self):
        output_path = os.path.join(self.tmp_dir, "zip.docx")
        content = ArtifactContent(title="ZIP Test", sections=[])
        await self.generator.generate(content, output_path)
        import zipfile
        assert zipfile.is_zipfile(output_path)

    @pytest.mark.asyncio
    async def test_docx_has_document_xml(self):
        output_path = os.path.join(self.tmp_dir, "xml.docx")
        content = ArtifactContent(title="XML Test", sections=[])
        await self.generator.generate(content, output_path)
        import zipfile
        with zipfile.ZipFile(output_path, "r") as zf:
            assert "word/document.xml" in zf.namelist()


# ============================================================
# TEST 3: XLSX Generation
# ============================================================
class TestXLSXGeneration:
    def setup_method(self):
        self.generator = XLSXGenerator()
        self.tmp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_generate_basic_xlsx(self):
        output_path = os.path.join(self.tmp_dir, "test.xlsx")
        content = ArtifactContent(
            title="Test XLSX",
            tables=[[["Header 1", "Header 2"], ["Value 1", "Value 2"]]],
        )
        metadata = await self.generator.generate(content, output_path)
        assert os.path.exists(output_path)
        assert metadata.format == ArtifactFormat.XLSX

    @pytest.mark.asyncio
    async def test_validate_xlsx(self):
        output_path = os.path.join(self.tmp_dir, "validate.xlsx")
        content = ArtifactContent(
            title="Validate XLSX",
            tables=[[["Col A", "Col B"], ["1", "2"], ["3", "4"]]],
        )
        await self.generator.generate(content, output_path)
        result = await self.generator.validate(output_path)
        assert result["valid"] is True
        assert result.get("sheet_count", 0) > 0

    @pytest.mark.asyncio
    async def test_xlsx_has_metadata_sheet(self):
        output_path = os.path.join(self.tmp_dir, "meta.xlsx")
        content = ArtifactContent(title="Meta Test", sections=[])
        await self.generator.generate(content, output_path)
        from openpyxl import load_workbook
        wb = load_workbook(output_path, read_only=True)
        assert "Metadata" in wb.sheetnames
        wb.close()


# ============================================================
# TEST 4: PPTX Generation
# ============================================================
class TestPPTXGeneration:
    def setup_method(self):
        self.generator = PPTXGenerator()
        self.tmp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_generate_basic_pptx(self):
        output_path = os.path.join(self.tmp_dir, "test.pptx")
        content = ArtifactContent(
            title="Test Presentation",
            subtitle="Subtitle",
            sections=[
                DocumentSection(title="Slide 1", content="Content for slide 1.", level=1),
            ],
        )
        metadata = await self.generator.generate(content, output_path)
        assert os.path.exists(output_path)
        assert metadata.format == ArtifactFormat.PPTX

    @pytest.mark.asyncio
    async def test_validate_pptx(self):
        output_path = os.path.join(self.tmp_dir, "validate.pptx")
        content = ArtifactContent(
            title="Validate PPTX",
            sections=[
                DocumentSection(title="Section A", content="Content A.", level=1),
                DocumentSection(title="Section B", content="Content B.", level=1),
            ],
        )
        await self.generator.generate(content, output_path)
        result = await self.generator.validate(output_path)
        assert result["valid"] is True
        assert result.get("slide_count", 0) >= 2


# ============================================================
# TEST 5: Artifact Validation
# ============================================================
class TestArtifactValidation:
    def setup_method(self):
        self.validator = ArtifactValidator()
        self.tmp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_validate_pdf(self):
        path = os.path.join(self.tmp_dir, "v.pdf")
        gen = PDFGenerator()
        await gen.generate(ArtifactContent(title="V"), path)
        result = await self.validator.validate(path, ArtifactFormat.PDF)
        assert result["valid"] is True

    @pytest.mark.asyncio
    async def test_validate_nonexistent(self):
        result = await self.validator.validate("/nonexistent.pdf", ArtifactFormat.PDF)
        assert result["valid"] is False

    @pytest.mark.asyncio
    async def test_validate_empty_file(self):
        path = os.path.join(self.tmp_dir, "empty.pdf")
        with open(path, "w") as f:
            pass
        result = await self.validator.validate(path, ArtifactFormat.PDF)
        assert result["valid"] is False


# ============================================================
# TEST 6: Artifact Verification
# ============================================================
class TestArtifactVerification:
    def setup_method(self):
        self.verifier = ArtifactVerifier()
        self.tmp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    @pytest.mark.asyncio
    async def test_verify_pdf(self):
        path = os.path.join(self.tmp_dir, "verify.pdf")
        gen = PDFGenerator()
        content = ArtifactContent(
            title="Verify Test",
            sections=[DocumentSection(title="S1", content="C1", level=1)],
        )
        metadata = await gen.generate(content, path)
        validation = await gen.validate(path)
        result = await self.verifier.verify(path, content, metadata, validation)
        assert result["verified"] is True
        assert result["quality_score"] > 0.5

    @pytest.mark.asyncio
    async def test_verify_fails_on_invalid(self):
        content = ArtifactContent(title="")
        metadata = ArtifactMetadata(title="", format=ArtifactFormat.PDF)
        result = await self.verifier.verify("/nonexistent", content, metadata, {"valid": False})
        assert result["verified"] is False


# ============================================================
# TEST 7: Artifact Storage & User Isolation
# ============================================================
class TestArtifactStorage:
    def setup_method(self):
        self.storage = ArtifactStorage()
        self.tmp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        import shutil
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_store_and_retrieve(self):
        src = os.path.join(self.tmp_dir, "src.pdf")
        with open(src, "wb") as f:
            f.write(b"%PDF-1.4 test content")
        stored = self.storage.store("user1", "art1", src, "test.pdf")
        assert os.path.exists(stored)
        path = self.storage.get_path("user1", "art1", "test.pdf")
        assert path is not None

    def test_user_isolation(self):
        src = os.path.join(self.tmp_dir, "iso.pdf")
        with open(src, "wb") as f:
            f.write(b"%PDF-1.4 test")
        self.storage.store("userA", "art1", src, "file.pdf")
        # User B should not find it
        path = self.storage.get_path("userB", "art1", "file.pdf")
        assert path is None

    def test_delete(self):
        src = os.path.join(self.tmp_dir, "del.pdf")
        with open(src, "wb") as f:
            f.write(b"%PDF-1.4 test")
        self.storage.store("user1", "art2", src, "del.pdf")
        deleted = self.storage.delete("user1", "art2", "del.pdf")
        assert deleted is True
        assert self.storage.get_path("user1", "art2", "del.pdf") is None


# ============================================================
# TEST 8: Security - Filename Sanitization
# ============================================================
class TestArtifactSecurity:
    def test_sanitize_filename(self):
        assert ArtifactSecurity.sanitize_filename("../../etc/passwd") == "passwd"
        assert ArtifactSecurity.sanitize_filename("../../../evil.pdf") == "evil.pdf"
        assert ArtifactSecurity.sanitize_filename("normal file.pdf") == "normal_file.pdf"
        assert ArtifactSecurity.sanitize_filename("") == "untitled"
        assert ArtifactSecurity.sanitize_filename("file<>|?*.pdf") == "file_.pdf"
        assert ArtifactSecurity.sanitize_filename("a" * 300)[:200] == "a" * 200
        assert ArtifactSecurity.sanitize_filename("\x00bad.pdf") == "bad.pdf"
        # Path traversal removed
        safe = ArtifactSecurity.sanitize_filename("../../secret.key")
        assert ".." not in safe
        assert "/" not in safe

    def test_validate_path(self):
        assert ArtifactSecurity.validate_path("/base", "file.pdf") is True
        assert ArtifactSecurity.validate_path("/base", "../etc/passwd") is False
        assert ArtifactSecurity.validate_path("/base", "sub/dir/file.pdf") is True

    def test_sanitize_xlsx_formula(self):
        assert ArtifactSecurity.sanitize_for_xlsx("=HYPERLINK('evil')").startswith("'")
        assert ArtifactSecurity.sanitize_for_xlsx("+cmd|'/C calc'!A0").startswith("'")
        assert ArtifactSecurity.sanitize_for_xlsx("-SUM(A1:A10)").startswith("'")
        assert ArtifactSecurity.sanitize_for_xlsx("normal text") == "normal text"

    def test_compute_checksum(self):
        src = os.path.join(tempfile.mkdtemp(), "checksum.txt")
        with open(src, "w") as f:
            f.write("test content")
        checksum = ArtifactSecurity.compute_checksum(src)
        assert len(checksum) == 64  # SHA256 hex

    def test_generate_safe_filename(self):
        name = ArtifactSecurity.generate_safe_filename("My Report", "pdf")
        assert name.endswith(".pdf")
        assert "/" not in name
        assert "\\" not in name


# ============================================================
# TEST 9: Templates
# ============================================================
class TestTemplates:
    def test_list_templates(self):
        templates = list_templates()
        assert len(templates) > 0

    def test_get_template(self):
        t = get_template("report")
        assert t is not None
        assert t.name == "Report"

    def test_build_content(self):
        t = get_template("report")
        content = t.build_content("My Report")
        assert content.title == "My Report"
        assert len(content.sections) > 0


# ============================================================
# TEST 10: Artifact Metadata
# ============================================================
class TestArtifactMetadata:
    def test_to_dict(self):
        m = ArtifactMetadata(
            id="test-id",
            user_id="user1",
            title="Test",
            format=ArtifactFormat.PDF,
            status=ArtifactStatus.READY,
        )
        d = m.to_dict()
        assert d["id"] == "test-id"
        assert d["format"] == "pdf"
        assert d["status"] == "ready"

    def test_defaults(self):
        m = ArtifactMetadata()
        assert m.status == ArtifactStatus.GENERATING
        assert m.size_bytes == 0


# ============================================================
# TEST 11: DocumentSection
# ============================================================
class TestDocumentSection:
    def test_section_creation(self):
        s = DocumentSection(
            title="Test",
            content="Content",
            level=2,
            tables=[[["A", "B"]]],
        )
        assert s.title == "Test"
        assert s.level == 2
        assert len(s.tables) == 1


# ============================================================
# TEST 12: Format Constants
# ============================================================
class TestFormatConstants:
    def test_mime_types(self):
        assert "pdf" in MIME_TYPES
        assert "docx" in MIME_TYPES
        assert "xlsx" in MIME_TYPES
        assert "pptx" in MIME_TYPES

    def test_extensions(self):
        assert EXTENSIONS[ArtifactFormat.PDF] == ".pdf"
        assert EXTENSIONS[ArtifactFormat.DOCX] == ".docx"
        assert EXTENSIONS[ArtifactFormat.XLSX] == ".xlsx"
        assert EXTENSIONS[ArtifactFormat.PPTX] == ".pptx"


# ============================================================
# TEST 13: Built-in Skill Registration
# ============================================================
class TestDocumentGenerationSkill:
    def test_skill_exists(self):
        from backend.app.skills.builtin.skills import get_builtin_skills
        skills = get_builtin_skills()
        doc_gen = [s for s in skills if s.slug == "document-generation"]
        assert len(doc_gen) == 1
        assert doc_gen[0].category.value == "document"

    def test_skill_has_schemas(self):
        from backend.app.skills.builtin.skills import get_builtin_skills
        skills = get_builtin_skills()
        doc_gen = [s for s in skills if s.slug == "document-generation"][0]
        assert "format" in doc_gen.input_schema["properties"]
        assert "title" in doc_gen.input_schema["properties"]


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
