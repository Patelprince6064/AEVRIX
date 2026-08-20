# Files & Document Processing

NOVA Agent Phase 5 adds secure file upload, multi-format extraction, and full-text search across uploaded documents.

---

## Supported Formats

| Extension | MIME Type | Processor |
|-----------|-----------|-----------|
| `.txt` | `text/plain` | `TextDocumentProcessor` |
| `.csv` | `text/csv` | `CSVDocumentProcessor` |
| `.json` | `application/json` | `JSONDocumentProcessor` |
| `.pdf` | `application/pdf` | `PDFDocumentProcessor` |
| `.docx` | `application/vnd.openxmlformats-officedocument.wordprocessingml.document` | `DocxDocumentProcessor` |
| `.xlsx` | `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` | `XLSXDocumentProcessor` |
| `.md` | `text/markdown` | `MarkdownDocumentProcessor` |

---

## Upload API

```http
POST /api/files/upload
Content-Type: multipart/form-data

file=<binary>
conversation_id=<optional UUID>
```

**Response:**
```json
{
  "id": "uuid",
  "filename": "report.csv",
  "file_type": "csv",
  "mime_type": "text/csv",
  "size_bytes": 4096,
  "size_formatted": "4.0 KB",
  "sha256_hash": "abc123...",
  "created_at": "2026-08-21T02:17:00Z"
}
```

---

## File Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/files/upload` | Upload a file |
| `GET` | `/api/files` | List all files |
| `GET` | `/api/files/{id}` | Get file metadata |
| `GET` | `/api/files/{id}/preview` | Get structured preview |
| `GET` | `/api/files/{id}/search?q=query` | Full-text search |
| `GET` | `/api/files/{id}/download` | Download raw file |
| `DELETE` | `/api/files/{id}` | Delete file |

---

## Agent File Tools

### `file_list`
Lists all uploaded files, with optional type filter.

```json
{"filter_type": "csv"}
```

### `file_info`
Returns structural metadata (row count, columns, pages, etc.).

```json
{"file_path_or_id": "data.csv"}
```

### `file_read`
Extracts and returns document content up to a character limit.

```json
{"file_path_or_id": "report.pdf", "max_characters": 5000}
```

### `file_search`
Keyword search within document chunks — returns ranked snippets.

```json
{"file_path_or_id": "report.txt", "query": "revenue Q3", "max_results": 5}
```

### `file_delete`
Permanently removes an uploaded file.

```json
{"file_path_or_id": "old_data.csv"}
```

---

## Document Processor Factory

```python
from agent.documents.factory import DocumentProcessorFactory

doc = DocumentProcessorFactory.extract_document("path/to/file.csv", max_chars=10000)
print(doc.content)          # Extracted text
print(doc.metadata)         # Row count, columns, etc.
chunks = doc.chunk_content()  # Split into 3000-char chunks
results = doc.search_chunks("revenue")  # Ranked snippet search
```

---

## Security

- **Extension allow-list**: Only supported formats accepted
- **Magic byte verification**: PDF and Office files verified against binary signatures
- **Filename sanitization**: Path traversal, null bytes, and special characters stripped
- **Size limit**: 50 MB per file, 500 MB total per user
- **Storage isolation**: Files stored with UUID names, not original filenames
