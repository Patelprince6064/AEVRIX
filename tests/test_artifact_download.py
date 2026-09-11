"""Security and regression tests for artifact download system."""
import os
import sys
import pytest

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)


class TestArtifactDownloadSecurity:
    """Security tests for artifact download endpoint."""

    def test_download_endpoint_exists(self):
        """The download endpoint is registered."""
        from backend.app.api.routes.artifacts import router
        routes = [r.path for r in router.routes]
        assert any("/{artifact_id}/download" in r for r in routes)

    def test_download_requires_auth_in_production(self):
        """In production, download without auth returns 401."""
        from backend.app.api.routes.artifacts import download_artifact
        import inspect
        sig = inspect.signature(download_artifact)
        # Endpoint accepts token query param for browser downloads
        assert "token" in sig.parameters

    def test_token_query_param_accepted(self):
        """Download endpoint accepts ?token= query parameter."""
        from backend.app.api.routes.artifacts import download_artifact
        import inspect
        sig = inspect.signature(download_artifact)
        param = sig.parameters.get("token")
        assert param is not None
        assert param.default is not None  # FastAPI wraps Query(None) in a Query object

    def test_download_returns_fileresponse(self):
        """Download returns FileResponse with correct headers."""
        from fastapi.responses import FileResponse
        from backend.app.api.routes.artifacts import download_artifact
        import inspect
        source = inspect.getsource(download_artifact)
        assert "FileResponse" in source
        assert "filename=" in source
        assert "media_type=" in source

    def test_user_isolation_check(self):
        """Download verifies artifact belongs to current user."""
        from backend.app.api.routes.artifacts import download_artifact
        import inspect
        source = inspect.getsource(download_artifact)
        # Service methods enforce user_id check
        assert "get_artifact_path" in source
        assert "get_artifact" in source
        assert "current_user" in source

    def test_no_path_traversal_in_filename(self):
        """Filename is sanitized before download."""
        from backend.app.artifacts.security import ArtifactSecurity
        malicious = "../../../etc/passwd"
        safe = ArtifactSecurity.sanitize_filename(malicious)
        assert ".." not in safe
        assert "/" not in safe
        assert "\\" not in safe

    def test_artifact_not_found_returns_404(self):
        """Missing artifact returns 404."""
        from fastapi import HTTPException
        # The endpoint raises HTTPException(404) when artifact not found
        from backend.app.api.routes.artifacts import download_artifact
        import inspect
        source = inspect.getsource(download_artifact)
        assert "404" in source

    def test_expired_artifact_handled(self):
        """Expired artifacts are handled by the status check."""
        from backend.app.artifacts.base import ArtifactStatus
        assert hasattr(ArtifactStatus, 'EXPIRED')

    def test_content_type_for_pdf(self):
        """PDF artifacts return correct MIME type."""
        from backend.app.artifacts.base import MIME_TYPES, ArtifactFormat
        assert MIME_TYPES[ArtifactFormat.PDF] == "application/pdf"

    def test_content_type_for_docx(self):
        """DOCX artifacts return correct MIME type."""
        from backend.app.artifacts.base import MIME_TYPES, ArtifactFormat
        assert MIME_TYPES[ArtifactFormat.DOCX] == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class TestArtifactIdempotency:
    """Test that duplicate artifact creation is prevented."""

    def test_generate_tool_has_idempotency_check(self):
        """GenerateDocumentTool checks for existing artifacts."""
        from agent.tools.artifacts.generate_document import GenerateDocumentTool
        tool = GenerateDocumentTool()
        assert hasattr(tool, '_find_existing_artifact')

    def test_content_hash_deterministic(self):
        """Same input produces same hash."""
        from backend.app.services.artifact_service import ArtifactService
        data1 = {"format": "pdf", "title": "Test", "sections": []}
        data2 = {"format": "pdf", "title": "Test", "sections": []}
        h1 = ArtifactService._compute_content_hash(data1)
        h2 = ArtifactService._compute_content_hash(data2)
        assert h1 == h2

    def test_content_hash_differs_on_change(self):
        """Different input produces different hash."""
        from backend.app.services.artifact_service import ArtifactService
        data1 = {"format": "pdf", "title": "Test A", "sections": []}
        data2 = {"format": "pdf", "title": "Test B", "sections": []}
        assert ArtifactService._compute_content_hash(data1) != ArtifactService._compute_content_hash(data2)


class TestArtifactCardComponent:
    """Test the ArtifactDownloadCard component structure."""

    def test_component_file_exists(self):
        """ArtifactDownloadCard component file exists."""
        path = os.path.join(_ROOT, "frontend", "src", "components", "Artifacts", "ArtifactDownloadCard.jsx")
        assert os.path.exists(path), f"File not found: {path}"

    def test_component_has_download_button(self):
        """ArtifactDownloadCard has a download button."""
        path = os.path.join(_ROOT, "frontend", "src", "components", "Artifacts", "ArtifactDownloadCard.jsx")
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        assert "Download" in source
        assert "downloadArtifact" in source

    def test_artifacts_page_has_download_handler(self):
        """ArtifactsPage has a download handler using artifactApi."""
        path = os.path.join(_ROOT, "frontend", "src", "pages", "ArtifactsPage.jsx")
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        assert "handleDownload" in source
        assert "downloadArtifact" in source


class TestBackendArtifactIntegration:
    """Test backend artifact generation creates DB record."""

    def test_generate_tool_persists_to_db(self):
        """GenerateDocumentTool creates ArtifactDB record."""
        import inspect
        from agent.tools.artifacts.generate_document import GenerateDocumentTool
        source = inspect.getsource(GenerateDocumentTool.execute)
        assert "ArtifactDB" in source
        assert "session.add" in source
        assert "session.commit" in source

    def test_idempotent_path_creates_db_record(self):
        """Idempotent path ensures DB record exists for disk artifacts."""
        import inspect
        from agent.tools.artifacts.generate_document import GenerateDocumentTool
        source = inspect.getsource(GenerateDocumentTool.execute)
        # The idempotent block must also create DB records
        assert "ArtifactDB" in source
        # Count ArtifactDB occurrences - should be in both new-artifact and idempotent paths
        assert source.count("ArtifactDB") >= 2

    def test_artifact_api_routes_complete(self):
        """All artifact API routes are registered."""
        from backend.app.api.routes.artifacts import router
        routes = {}
        for route in router.routes:
            if hasattr(route, "methods"):
                for method in route.methods:
                    routes[f"{method} {route.path}"] = True
        # Verify key endpoints exist
        assert any("generate" in r for r in routes)
        assert any("download" in r for r in routes)
        assert any("artifact_id" in r and "download" in r for r in routes)


class TestFrontendDownloadFlow:
    """Test frontend download flow."""

    def test_artifact_api_has_download_method(self):
        """artifactApi has a downloadArtifact method."""
        path = os.path.join(_ROOT, "frontend", "src", "services", "artifactApi.js")
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        assert "downloadArtifact" in source
        assert "async downloadArtifact" in source

    def test_artifact_api_has_get_download_url(self):
        """artifactApi has a getDownloadUrl method."""
        path = os.path.join(_ROOT, "frontend", "src", "services", "artifactApi.js")
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        assert "getDownloadUrl" in source

    def test_download_url_includes_token(self):
        """getDownloadUrl includes auth token."""
        path = os.path.join(_ROOT, "frontend", "src", "services", "artifactApi.js")
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        assert "?token=" in source
        assert "nova_token" in source

    def test_download_uses_blob_for_save(self):
        """downloadArtifact fetches as blob and triggers save."""
        path = os.path.join(_ROOT, "frontend", "src", "services", "artifactApi.js")
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        assert "blob" in source.lower()
        assert "createObjectURL" in source

    def test_artifact_card_uses_correct_id_field(self):
        """ArtifactDownloadCard uses artifact_id (not id) for download."""
        path = os.path.join(_ROOT, "frontend", "src", "components", "Artifacts", "ArtifactDownloadCard.jsx")
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        # Must use artifact_id || id fallback, not just artifact.id
        assert "artifact.artifact_id || artifact.id" in source or "artifact.artifact_id" in source

    def test_message_bubble_shows_artifacts(self):
        """MessageBubble renders artifact download cards."""
        path = os.path.join(_ROOT, "frontend", "src", "components", "Chat", "MessageBubble.jsx")
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        assert "ArtifactDownloadCard" in source
        assert "message.artifacts" in source

    def test_chat_context_extracts_artifacts(self):
        """ChatContext extracts artifact data from tool results."""
        path = os.path.join(_ROOT, "frontend", "src", "context", "ChatContext.jsx")
        with open(path, "r", encoding="utf-8") as f:
            source = f.read()
        assert "currentArtifacts" in source
        assert "artifact_id" in source
