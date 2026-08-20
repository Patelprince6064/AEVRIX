# File & Sandbox Security Policy

NOVA Agent enforces strict security policies across file ingestion, storage, AST analysis, and execution.

---

## File Ingestion Security

### 1. Extension Allow-list
Only explicitly supported document and dataset formats are permitted:
- Allowed: `.txt`, `.csv`, `.json`, `.pdf`, `.docx`, `.xlsx`, `.md`
- Blocked: `.exe`, `.bat`, `.cmd`, `.sh`, `.dll`, `.py`, `.bin`, `.jar`, `.vbs`, `.ps1`

### 2. Magic Byte Verification
To prevent extension spoofing (e.g. renaming an executable to `.pdf`), file headers are checked:
- **PDF**: Must begin with `%PDF-` signature
- **DOCX / XLSX**: Must be valid ZIP packages starting with `PK\x03\x04`

### 3. Path Traversal & Name Sanitization
All filenames are cleaned using `FileValidator.sanitize_filename`:
- Directory separators (`/`, `\`) and `..` sequences are stripped
- Special shell characters and null bytes (`\x00`) are removed
- Filename length is capped to 200 characters

### 4. Storage Quotas & Isolation
- Max size per file: **50 MB**
- Max user storage quota: **500 MB**
- Files are saved with UUIDs on disk to prevent filesystem collisions and overwrites

---

## Python Sandbox Security

### 1. Static AST Policy (`sandbox/policy.py`)
Code is parsed into an Abstract Syntax Tree (AST) before execution. The following operations are statically rejected:
- **Process spawning**: `subprocess`, `os.system`, `os.popen`, `os.spawn*`, `pty`
- **Networking**: `socket`, `requests`, `urllib`, `http.client`, `ftplib`
- **Dynamic evaluation**: `eval()`, `exec()`, `compile()`, `__import__()`
- **Native/Low-level access**: `ctypes`, `_winapi`, `msvcrt`
- **State inspection**: `globals()`, `locals()`

### 2. Subprocess Isolation
- Executed in disposable temporary workspace directories (`tempfile.mkdtemp()`)
- Workspaces are guaranteed to be cleaned up in `finally` blocks
- Subprocess environment is stripped of all host secrets, OpenAI keys, database credentials, and auth tokens
- Hard execution timeout enforced via `asyncio.wait_for` (default: 30 seconds)
