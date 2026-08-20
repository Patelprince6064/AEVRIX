# Document Processing Engine

The NOVA Agent Document Processing Engine normalizes and extracts text, tabular structures, and hierarchical metadata from multiple file formats.

---

## Architecture

The document extraction subsystem is organized around the `DocumentProcessor` base class and `DocumentProcessorFactory`:

```
agent/documents/
├── base.py       # DocumentProcessor ABC & ExtractedDocument container
├── text.py       # Plain text (.txt, .log)
├── csv_doc.py    # Delimited tabular files (.csv, .tsv)
├── json_doc.py   # JSON structures and config files
├── pdf.py        # PDF documents (pypdf)
├── docx.py       # Microsoft Word files (python-docx)
├── xlsx.py       # Microsoft Excel spreadsheets (openpyxl)
├── markdown.py   # Markdown files (.md)
└── factory.py    # DocumentProcessorFactory router
```

---

## Data Structure: `ExtractedDocument`

Every document extractor returns a normalized `ExtractedDocument` object:

```python
@dataclass
class ExtractedDocument:
    filename: str
    file_type: str
    content: str
    metadata: Dict[str, Any]
    character_count: int
    page_count: Optional[int]
    row_count: Optional[int]
    column_names: Optional[List[str]]
    chunks: List[str]
    created_at: datetime
```

### Methods
- `chunk_content(chunk_size=3000, overlap=200)`: Splits document into searchable overlapping segments.
- `search_chunks(query, max_results=5)`: Performs BM25-style keyword search and returns ranked snippets with scores.
- `to_dict()`: Serializes metadata and content preview for frontend modals.

---

## Formats & Capabilities

### 1. Tabular Data (`.csv`, `.tsv`)
- Extracts total row count and column headers
- Formats first 25 rows as clean GitHub-flavored Markdown tables for LLM prompt context
- Generates summary statistics

### 2. PDF Documents (`.pdf`)
- Extracts text per page using `pypdf`
- Tracks total page count
- Preserves document outline / bookmarks if present

### 3. Word Documents (`.docx`)
- Extracts headings, paragraphs, and embedded table contents using `python-docx`
- Preserves document hierarchy

### 4. Excel Workbooks (`.xlsx`)
- Detects all sheet names using `openpyxl`
- Extracts rows and headers per sheet
- Formats structured preview tables

### 5. Structured Data (`.json`)
- Analyzes root schema (object vs array)
- Formats formatted JSON previews (up to 20 items for arrays, key listings for objects)

### 6. Markdown (`.md`)
- Parses heading structure (`#`, `##`, `###`)
- Counts code blocks and word counts
