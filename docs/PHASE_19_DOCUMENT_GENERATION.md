# PHASE 19: Document & Artifact Generation System

## Architecture

```
User Request
    |
    v
Intent Detection (Skills Discovery)
    |
    v
Planning (Agent Loop / Workflow)
    |
    v
Content Collection (Memory / RAG / Web / Browser / Python / Tools)
    |
    v
Artifact Generation Service
    |
    +-- PDF Generator (ReportLab)
    +-- DOCX Generator (python-docx)
    +-- XLSX Generator (openpyxl)
    +-- PPTX Generator (python-pptx)
    |
    v
Validation (format-specific checks)
    |
    v
Verification (quality scoring)
    |
    v
Secure Storage (user-isolated)
    |
    v
Download / Preview
```

## Supported Formats

| Format | Library | Extensions |
|--------|---------|------------|
| PDF | ReportLab | .pdf |
| DOCX | python-docx | .docx |
| XLSX | openpyxl | .xlsx |
| PPTX | python-pptx | .pptx |

## Core Components

### Generators (`backend/app/artifacts/`)
- `base.py` — Abstract `ArtifactGenerator` ABC, enums (`ArtifactFormat`, `ArtifactStatus`), data models (`ArtifactContent`, `DocumentSection`, `ArtifactMetadata`)
- `pdf_generator.py` — Professional PDF with title page, headings, paragraphs, tables, lists, headers/footers, page numbers, sources
- `docx_generator.py` — Professional Word documents with headings, paragraphs, tables, lists, page breaks, headers/footers
- `xlsx_generator.py` — Excel workbooks with multiple sheets, styled headers, auto-width columns, freeze panes, formula injection protection
- `pptx_generator.py` — PowerPoint presentations with title slides, content slides, table slides, section dividers

### Validation (`backend/app/artifacts/validator.py`)
- Format-specific validation (PDF header, ZIP structure for DOCX, workbook open for XLSX, slide count for PPTX)
- File existence, size, and content checks

### Verification (`backend/app/artifacts/verifier.py`)
- Quality scoring (0.0–1.0)
- Checks: file valid, file size, title present, sections exist, format-specific (pages/sheets/slides), sources included
- Failed verification prevents READY status

### Storage (`backend/app/artifacts/storage.py`)
- User-isolated directories (`data/artifacts/{user_id}/`)
- Path traversal prevention
- File lifecycle: store → retrieve → delete

### Security (`backend/app/artifacts/security.py`)
- Filename sanitization (path traversal, control chars, null bytes, unsafe characters)
- Path traversal validation
- XLSX formula injection prevention (prefix `=`, `+`, `-`, `@` with `'`)
- SHA256 checksums
- File safety validation

### Templates (`backend/app/artifacts/templates.py`)
- 8 built-in templates: Report, Research Report, Project Report, Technical Documentation, Presentation, Data Analysis, Resume, Invoice
- Modular template system with section definitions

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/artifacts/generate` | Generate an artifact (sync) |
| POST | `/api/artifacts/generate-stream` | Generate with SSE streaming |
| GET | `/api/artifacts/` | List user artifacts |
| GET | `/api/artifacts/templates` | List available templates |
| GET | `/api/artifacts/{id}` | Get artifact metadata |
| GET | `/api/artifacts/{id}/download` | Download artifact file |
| DELETE | `/api/artifacts/{id}` | Delete artifact |
| POST | `/api/artifacts/{id}/validate` | Validate artifact file |

## SSE Events

| Event | Description |
|-------|-------------|
| `artifact_generation_started` | Generation initiated |
| `artifact_content_prepared` | Content structured |
| `artifact_generation_progress` | Generation in progress |
| `artifact_validation_started` | Validation began |
| `artifact_validation_completed` | Validation finished |
| `artifact_verification_started` | Verification began |
| `artifact_verification_completed` | Verification finished |
| `artifact_ready` | Artifact ready for download |
| `artifact_failed` | Generation failed |

## Database

### ArtifactDB Table
- `id` (String(36), PK)
- `user_id` (String(36), indexed)
- `filename` (String(255))
- `format` (String(10), indexed)
- `mime_type` (String(100))
- `size_bytes` (Integer)
- `status` (String(20), indexed)
- `title` (String(500))
- `description` (Text)
- `source` (String(50))
- `sources_json` (Text)
- `checksum` (String(64))
- `page_count` (Integer, nullable)
- `sheet_count` (Integer, nullable)
- `slide_count` (Integer, nullable)
- `metadata_json` (Text)
- `created_at`, `updated_at`, `expires_at` (DateTime)

## Skill Integration

Document Generation Skill (`sys-document-generation`):
- Category: document
- Formats: pdf, docx, xlsx, pptx
- Tools: web_search, file_read, file_write, document_search, python_execute
- Agents: writing, research, verification, document
- Supports research-first and auto-verify options

## Security Controls

1. **User Isolation**: Every artifact belongs to a user; cross-user access blocked
2. **Filename Sanitization**: Path traversal, null bytes, control chars removed
3. **Path Traversal Prevention**: All storage operations validated
4. **Formula Injection Protection**: XLSX user input prefixed with `'`
5. **Size Limits**: Configurable per format (default 20MB PDF/DOCX/XLSX, 50MB PPTX)
6. **Generation Timeout**: 120 seconds max
7. **Artifact Count Limit**: 100 per user
8. **File Validation**: Format-specific validation before marking READY
9. **Quality Verification**: Score-based verification with minimum threshold
10. **Checksum**: SHA256 integrity verification

## Frontend

- Artifacts Page (`/agent/*` with artifacts tab)
- Artifact cards with format icon, status, size, date
- Generate modal with format selector, title, subtitle, template, content
- Download and delete actions
- Search/filter artifacts
- SSE streaming for generation progress

## Files Created

| File | Description |
|------|-------------|
| `backend/app/artifacts/__init__.py` | Package init |
| `backend/app/artifacts/base.py` | Base abstractions |
| `backend/app/artifacts/pdf_generator.py` | PDF generator |
| `backend/app/artifacts/docx_generator.py` | DOCX generator |
| `backend/app/artifacts/xlsx_generator.py` | XLSX generator |
| `backend/app/artifacts/pptx_generator.py` | PPTX generator |
| `backend/app/artifacts/validator.py` | File validation |
| `backend/app/artifacts/verifier.py` | Quality verification |
| `backend/app/artifacts/storage.py` | Secure storage |
| `backend/app/artifacts/security.py` | Security utilities |
| `backend/app/artifacts/templates.py` | Document templates |
| `backend/app/schemas/artifacts.py` | Pydantic schemas |
| `backend/app/services/artifact_service.py` | Artifact service |
| `backend/app/api/routes/artifacts.py` | API routes |
| `backend/alembic/versions/b1c2d3e4f5a6_add_artifacts_table.py` | DB migration |
| `frontend/src/services/artifactApi.js` | Frontend API client |
| `frontend/src/pages/ArtifactsPage.jsx` | Artifacts page |
| `tests/test_phase19.py` | Test suite |

## Files Modified

| File | Changes |
|------|---------|
| `backend/app/db/models.py` | Added `ArtifactDB` model |
| `backend/app/api/routes/__init__.py` | Registered artifacts router |
| `backend/app/core/config.py` | Added Phase 19 settings |
| `backend/app/skills/builtin/skills.py` | Added document-generation skill |
| `backend/requirements.txt` | Added reportlab, python-pptx |
| `frontend/src/App.jsx` | Added artifacts page + sidebar navigation |
| `frontend/src/pages/ChatPage.jsx` | Added onNavigateArtifacts prop |

## Testing

- **37 Phase 19 tests**: All passing
- **14 Backend regression tests**: All passing
- **0 regressions**: Existing functionality preserved
