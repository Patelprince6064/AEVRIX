# Artifact Generation

## Overview

AEVRIX can generate professional documents in multiple formats: PDF, DOCX, XLSX, and PPTX.

## Implementation

- `backend/app/artifacts/base.py` — `ArtifactGenerator` abstract base, `ArtifactContent`, `ArtifactMetadata`
- `backend/app/artifacts/pdf_generator.py` — PDF generation via ReportLab
- `backend/app/artifacts/docx_generator.py` — DOCX generation via python-docx
- `backend/app/artifacts/xlsx_generator.py` — XLSX generation via openpyxl
- `backend/app/artifacts/pptx_generator.py` — PPTX generation via python-pptx
- `backend/app/artifacts/storage.py` — File storage and retrieval
- `backend/app/artifacts/templates.py` — Predefined document templates
- `backend/app/artifacts/validator.py` — Content validation before generation
- `backend/app/artifacts/verifier.py` — Post-generation verification
- `backend/app/artifacts/security.py` — File size and content security checks

## Supported Formats

| Format | Library | Extension | MIME Type |
|--------|---------|-----------|-----------|
| PDF | ReportLab | `.pdf` | `application/pdf` |
| DOCX | python-docx | `.docx` | `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| XLSX | openpyxl | `.xlsx` | `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` |
| PPTX | python-pptx | `.pptx` | `application/vnd.openxmlformats-officedocument.presentationml.presentation` |

## Content Model

`ArtifactContent` supports:
- Title, subtitle, author
- Nested sections with headings
- Tables (rows of cells)
- Bullet and numbered lists
- Footer text
- Source references
- Custom metadata and options

## Generation Flow

1. Content is validated against format-specific constraints
2. Security checks (file size limits, content scanning)
3. Generator creates the file in a temp directory
4. Post-generation verification (file integrity, page/sheet/slide count)
5. File stored in `data/generated/`
6. Metadata recorded in `ArtifactMetadata`

## Limits

- `MAX_PDF_SIZE_MB`: 20
- `MAX_DOCX_SIZE_MB`: 20
- `MAX_XLSX_SIZE_MB`: 20
- `MAX_PPTX_SIZE_MB`: 50
- `MAX_GENERATION_TIME`: 120s
- `MAX_ARTIFACTS_PER_USER`: 100
- `ARTIFACT_EXPIRY_MAX_HOURS`: 720 (30 days)
