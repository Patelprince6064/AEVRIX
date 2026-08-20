# Python Execution Sandbox

NOVA Agent Phase 5 adds a fully isolated Python code execution environment that allows the agent to perform data analysis, generate charts, and compute results — all within strict security boundaries.

---

## Architecture

```
PythonExecuteTool
    └── SandboxManager
            ├── CodeSecurityPolicy  (static AST analysis)
            ├── SandboxWorkspace    (isolated temp directory)
            └── SandboxRunner       (subprocess execution)
```

---

## Security Layers

### 1. Static AST Policy (`sandbox/policy.py`)

Before any code runs, the `CodeSecurityPolicy` parses the Python AST and rejects:

| Category | Blocked Examples |
|----------|-----------------|
| Network modules | `subprocess`, `socket`, `requests`, `urllib`, `http.client` |
| Shell escape | `os.system()`, `os.popen()`, `os.spawn*()` |
| Code injection | `eval()`, `exec()`, `compile()`, `__import__()` |
| Native access | `ctypes`, `_winapi`, `msvcrt`, `pty` |
| Reflection | `globals()`, `locals()` |

### 2. Sterile Environment

The subprocess runs with a stripped environment — only `PATH`, `SYSTEMROOT`, `WINDIR`, and `MPLBACKEND=Agg` are forwarded. API keys and credentials are never inherited.

### 3. Isolated Workspace

Each execution gets its own `tempfile.mkdtemp()` directory that is:
- Provisioned with read-only copies of input files
- Destroyed after every run (in `finally` block)

### 4. Resource Limits

| Limit | Default |
|-------|---------|
| Execution timeout | 30 seconds |
| Memory | 512 MB (OS-enforced) |
| Max output files | 20 |
| Max stdout | 10 MB |

---

## Agent Python Tools

### `python_execute`
Execute arbitrary Python code in the sandbox.

```json
{
  "code": "import pandas as pd\ndf = pd.read_csv('sales.csv')\nprint(df.describe())",
  "file_names": ["sales.csv"],
  "timeout_seconds": 30
}
```

**Response includes:**
- `stdout` — captured print output
- `stderr` — runtime errors
- `exit_code` — 0 on success
- `timed_out` — true if execution was killed
- `artifacts` — list of generated files (charts, CSVs, etc.)

### `python_analyze`
High-level dataset analysis — automatically generates a statistical summary and optionally a chart.

```json
{
  "file_name": "sales.csv",
  "task_description": "Show monthly revenue trend",
  "generate_chart": true
}
```

---

## Chart Generation

When code calls `plt.savefig("chart.png")`:
1. `SandboxRunner` detects the file in the workspace
2. `SandboxManager` copies it to `data/generated/gen_<uuid>_chart.png`
3. The artifact metadata (id, filename, mime_type, storage_path) is returned with the execution result
4. The frontend's `ToolCall.jsx` renders the PNG inline with a download link

---

## Allowed Libraries

The sandbox allows all Python standard library safe modules and:

| Library | Use Case |
|---------|----------|
| `pandas` | Data frames, CSV/XLSX reading, aggregation |
| `numpy` | Numerical computation |
| `matplotlib` | Chart generation (headless Agg backend) |
| `json`, `csv` | Parsing |
| `datetime`, `math`, `statistics` | Computation |
| `re`, `string` | Text processing |

---

## Example: Data Analysis Script

```python
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

df = pd.read_csv('sales.csv')

# Statistical summary
print(df.describe().to_string())

# Chart
df.groupby('month')['revenue'].sum().plot(kind='bar')
plt.title('Monthly Revenue')
plt.tight_layout()
plt.savefig('revenue_chart.png')
print('Chart saved: revenue_chart.png')
```
