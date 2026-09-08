# PHASE 19: Document & Artifact Generation System

## Architecture

AEVRIX Phase 19 enables the autonomous AI agent to transform information, research, conversation results, analysis, code output, and structured data into real downloadable files.

### Core Pipeline

```
User Request
    ↓
Intent Detection
    ↓
Planning
    ↓
Content / Data Collection (Memory / RAG / Web / Browser / Tools)
    ↓
Content Generation
    ↓
Document Structuring
    ↓
Artifact Generation (PDF / DOCX / XLSX / PPTX)
    ↓
File Validation
    ↓
Quality Verification
    ↓
Storage (per-user isolated)
    ↓
Download
```

## Supported Formats

| Format | Library | Extension | MIME Type |
|--------|---------|-----------|-----------|
| PDF | ReportLab | `.pdf` | `application/pdf` |
| DOCX | python-docx | `.docx` | `application/vnd.openxmlformats-officedocument.wordprocessingml.document` |
| XLSX | openpyxl | `.xlsx` | `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` |
| PPTX | python-pptx | `.pptx` | `application/vnd.openxmlformats-officedocument.presentationml.presentation` |

## Artifact Abstraction

### ArtifactGenerator (ABC)

```python
class ArtifactGenerator(ABC):
    @property
    def format(self) -> ArtifactFormat: ...
    async def generate(content, output_path, metadata) -> ArtifactMetadata: ...
    async def validate(file_path) -> Dict[str, Any]: ...
```

### ArtifactFormat

```python
class ArtifactFormat(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    XLSX = "xlsx"
    PPTX = "pptx"
```

### ArtifactStatus

```python
class ArtifactStatus(str, Enum):
    GENERATING = "generating"
    READY = "ready"
    FAILED = "failed"
    DELETED = "deleted"
    EXPIRED = "expired"
```

## PDF Generation

Features:
- Title page with customizable styling
- Headings (H1-H3) with consistent color scheme
- Body paragraphs with justified text
- Bullet and numbered lists
- Tables with styled headers
- Page breaks
- Headers (document title) and footers (page numbers)
- Table of contents (optional)
- Source citations / references
- Configurable margins (2cm default)

## DOCX Generation

Features:
- Title page with centered styling
- Headings with consistent color scheme
- Body paragraphs (Calibri 11pt)
- Bullet and numbered lists
- Tables with "Light Grid Accent 1" style
- Page breaks
- Headers and footers
- Page margins (2.5cm)

## XLSX Generation

Features:
- Multiple worksheets from data tables
- Auto-styled header rows (dark background, white text)
- Auto-adjusted column widths
- Frozen header panes
- Metadata sheet with document info
- Formula injection protection (escapes `=`, `+`, `-`, `@` prefixed values)

## PPTX Generation

Features:
- Title slide (16:9 widescreen)
- Section divider slides
- Content slides with title and body
- Table slides
- Speaker notes support
- Thank You closing slide
- Consistent color scheme

## Document Templates

8 built-in templates:

| ID | Name | Description |
|----|------|-------------|
| `report` | Report | Standard report with TOC, body, conclusion |
| `research_report` | Research Report | Methodology, findings, citations |
| `project_report` | Project Report | Milestones, risks, next steps |
| `technical_documentation` | Technical Documentation | Architecture, API, implementation |
| `presentation` | Presentation | Slide deck (PPTX format) |
| `data_analysis` | Data Analysis | Statistics, visualizations, insights |
| `resume` | Resume | Professional resume template |
| `invoice` | Invoice | Line items and totals |

## APIs

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/artifacts/generate` | Generate artifact (sync) |
| POST | `/api/artifacts/generate-stream` | Generate with SSE streaming |
| GET | `/api/artifacts/` | List user artifacts |
| GET | `/api/artifacts/{id}` | Get artifact metadata |
| GET | `/api/artifacts/{id}/download` | Download artifact file |
| DELETE | `/api/artifacts/{id}` | Delete artifact |
| POST | `/api/artifacts/{id}/validate` | Validate artifact |
| GET | `/api/artifacts/templates` | List available templates |

### Generate Request

```json
{
  "format": "pdf",
  "title": "AEVRIX Project Report",
  "subtitle": "Phase 19 Documentation",
  "content": "Plain text content...",
  "sections": [
    {
      "title": "Introduction",
      "content": "Section content...",
      "level": 1,
      "tables": [[["H1","H2"],["A","B"]]],
      "lists": [["item1","item2"]],
      "list_type": "bullet"
    }
  ],
  "tables": [[["Col1","Col2"],["Val1","Val2"]]],
  "sources": [{"title":"Source","url":"https://..."}],
  "template_id": "report",
  "options": {"include_toc": true, "include_sources": true},
  "filename": "custom_name",
  "expires_in_hours": 24
}
```

## Storage

- Per-user isolated directories: `data/artifacts/{user_id}/`
- Files named: `{artifact_id}_{filename}`
- Path traversal protection via `ArtifactSecurity.validate_path()`
- Automatic expiration cleanup (hourly background task)

## Validation

### File Validation

- File existence and non-empty check
- Format-specific validation:
  - **PDF**: Header check (`%PDF-`), page count via pypdf
  - **DOCX**: ZIP structure check, `word/document.xml` existence
  - **XLSX**: Workbook opens, worksheets exist
  - **PPTX**: Presentation opens, slides exist

### Quality Verification

- File size reasonable (>100 bytes)
- Title present in metadata
- Content sections exist
- Format-specific content checks (pages/sheets/slides)
- Sources included when requested
- Quality score 0.0-1.0 (below 0.5 = failed)

## Security

### Filename Sanitization

- Removes control characters
- Strips path traversal sequences (`../`, `..\\`)
- Removes null bytes
- Extracts basename only
- Replaces unsafe characters (`<>:"/\\|?*`)
- Enforces 200-character limit

### Path Traversal Protection

- `ArtifactSecurity.validate_path(base_dir, target_path)` ensures files stay within user directories
- All storage operations verify paths

### XLSX Formula Injection Prevention

- Detects dangerous formula prefixes: `=`, `+`, `-`, `@`
- Prefixes with single quote to force text interpretation

### Size Limits

| Format | Default Limit |
|--------|--------------|
| PDF | 20 MB |
| DOCX | 20 MB |
| XLSX | 20 MB |
| PPTX | 50 MB |

### Generation Timeout

- Default: 120 seconds per artifact

## User Isolation

Every artifact operation verifies:
1. Authentication (JWT Bearer token)
2. Authorization (user_id match)
3. Ownership (artifact.user_id == current user)

User A can NEVER access User B's artifacts.

## Source Tracking

When content is generated from external sources:
- Sources preserved in artifact metadata
- References included in document when `include_sources` is true
- Source format: `[1] Title - URL`
- No fabricated citations

## SSE Events

Streaming generation events:

| Event | Description |
|-------|-------------|
| `artifact_generation_started` | Generation begins |
| `artifact_content_prepared` | Content structured |
| `artifact_generation_progress` | Progress update |
| `artifact_validation_started` | Validation begins |
| `artifact_validation_completed` | Validation result |
| `artifact_verification_started` | Verification begins |
| `artifact_verification_completed` | Verification result |
| `artifact_ready` | Artifact ready for download |
| `artifact_failed` | Generation failed |
| `done` | Stream complete |

## Chat Integration

The `generate_document` agent tool enables natural language document creation:

```
User: "Create a PDF report about AI agents"
Agent: Uses generate_document tool with format="pdf", title="AI Agents Report"
```

Supported request patterns:
- "Create a PDF report about..."
- "Generate a Word document explaining..."
- "Create an Excel spreadsheet with..."
- "Make a PowerPoint presentation about..."

## RAG → Document

1. User uploads documents
2. RAG retrieves relevant information
3. AEVRIX generates document with retrieved content
4. Sources preserved

## Web → Document

1. Web search for information
2. Research and verification
3. Content generation
4. Document creation with source citations

## Browser → Document

1. Browser extracts structured information
2. Data normalization
3. Verification
4. Artifact generation (XLSX for tabular data, PDF/DOCX for reports)

## Memory → Document

- User preferences influence formatting
- No unrelated private memory exposed
- Relevant context applied

## Skill Integration

Document Generation Skill (`sys-document-generation`):
- Category: document
- Supports: PDF, DOCX, XLSX, PPTX
- Integrates with: web_search, file_read, document_search, python_execute
- Agents: writing, research, verification, document

## Frontend

### Artifacts Page

- Grid view of generated artifacts
- Artifact cards with format icon, title, filename, size, status
- Actions: Download, Delete
- Search functionality
- Generate modal with format selection, title, template, content
- Preserves existing AEVRIX dark theme

### Chat Integration

When artifact is generated in chat:
- Artifact card displayed inline
- Quick actions: Open, Download, Delete

## Testing

37 automated tests covering:
- PDF generation and validation
- DOCX generation and validation
- XLSX generation and validation
- PPTX generation and validation
- Artifact validation system
- Quality verification
- Storage and user isolation
- Filename sanitization
- Path traversal protection
- Formula injection prevention
- Checksum computation
- Templates
- Metadata handling
- Format constants
- Document generation skill

## Performance

- PDF generation: ~0.1-0.5s depending on content
- DOCX generation: ~0.1-0.3s
- XLSX generation: ~0.1-0.2s
- PPTX generation: ~0.1-0.3s
- Validation: <0.1s
- Storage: <0.1s

## Known Limitations

1. No complex chart generation (basic tables only)
2. No image embedding from URLs (local images only)
3. No macro-enabled documents
4. No concurrent generation limit per user (configurable)
5. Template content is static (no dynamic data binding beyond placeholders)
