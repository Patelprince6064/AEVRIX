# Crawl4AI Web Research & Knowledge Ingestion (Phase 2)

> Specialized, high-throughput web research and content extraction capability for AEVRIX with Markdown normalization, deterministic deduplication, grounded claim attribution, strict SSRF/DNS security controls, and on-demand RAG ingestion.

---

## 1. Overview & Objective

AEVRIX integrates [Crawl4AI](https://github.com/unclecode/crawl4ai) as a dedicated web research and content extraction subsystem. While Phase 1 (Browser Use) handles interactive UI automation, clicks, form navigation, and stateful web actions, Phase 2 delivers a fast, bounded, headless web crawling and document extraction pipeline tailored for deep web research and knowledge ingestion.

### Key Capabilities
- **Specialized Web Research Pipeline:** Autonomous content extraction from documentation, blogs, and technical references without interactive browser overhead.
- **Multiple Crawl Modes:**
  - `single_page`: Clean extraction of a single targeted documentation or reference page.
  - `multi_page`: Bounded breadth-first crawl across user-specified starting URLs up to configured page count and depth.
  - `research_collection`: Multi-page crawling with query-targeted evidence extraction and candidate selection.
  - `structured_extraction`: Extracts headings, sections, links, metadata, and structured fields.
- **Content Normalization & Deduplication:** Cleans repetitive navigation elements, normalizes markdown hierarchy, strips malformed whitespace, and applies deterministic SHA-256 hash deduplication to eliminate duplicate pages before storage or indexing.
- **Direct RAG Ingestion Bridge:** Ingests research results on-demand into AEVRIX's existing RAG system (`KnowledgeIndexer` and `DocumentChunkDB`). Does not auto-ingest every crawl, ensuring user knowledge bases stay curated.
- **Grounded Research Evidence & Provenance:** Synthesizes research claims strictly attributed to extracted text excerpts and canonical source URLs without hallucination.
- **Hardened Security & Network Protection:** Multi-layer defense against SSRF, private IP scanning (RFC 1918, RFC 3927 link-local, loopback), AWS/GCP/Azure cloud metadata (`169.254.169.254`), non-HTTP schemes, and prompt injection payloads embedded in web content.
- **Unified Tool & REST Interfaces:** Integrated into AEVRIX's built-in tool registry (`web_research`), mounted under `/api/research/tasks*`, and visualized in a React UI panel within `BrowserPage.jsx`.

---

## 2. Architecture & Execution Flow

AEVRIX acts as the orchestrator. Crawl4AI is encapsulated as an isolated execution subsystem:

```text
User Request (Chat / UI / Mission / Planner)
                    │
                    ▼
┌─────────────────────────────────────────┐
│           AEVRIX Agent Planner          │
│   (Decomposes task, selects tool)       │
└───────────────────┬─────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│     WebResearchTool / REST Route        │
│   (Validates inputs, intent checks)     │
└───────────────────┬─────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│       WebResearchTaskService            │
│  (Lifecycle, concurrency, DB persist)   │
└───────────────────┬─────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│          CrawlSecurity Guard            │
│  (SSRF check, scheme, DNS resolution)   │
└───────────────────┬─────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│           Crawl4AIAdapter               │
│  (AsyncWebCrawler, bounded BFS crawl)   │
└───────────────────┬─────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│    Content Normalizer & Deduplicator    │
│    (Markdown cleanup, SHA-256 hashes)   │
└───────────────────┬─────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────┐
│    Evidence Extraction & Synthesis      │
│   (Claim-to-URL matching, citation)     │
└───────────────────┬─────────────────────┘
                    │
                    ▼ (Optional / User-authorized)
┌─────────────────────────────────────────┐
│       AEVRIX KnowledgeIndexer (RAG)     │
│   (Chunking, Embedding, Vector Store)   │
└─────────────────────────────────────────┘
```

---

## 3. Crawl Modes

The subsystem supports four distinct operational modes configured via `CrawlMode`:

| Mode | Input Parameters | Output | Primary Use Case |
|---|---|---|---|
| `single_page` | 1 URL, optional query | Clean markdown, title, metadata, links | Reading a specific documentation page or article |
| `multi_page` | 1+ URLs, `max_pages`, `max_depth` | List of page results, crawl stats | Crawling a documentation section or subsite |
| `research_collection` | Query, starting URLs, page budget | Filtered pages, deduplicated content, evidence candidates | Gathering research material around a specific research question |
| `structured_extraction` | URLs, extraction fields | Headings hierarchy, sections, links, metadata | Extracting tabular or hierarchical data |

---

## 4. Security & Network Defenses

Web crawling treats all external network targets and incoming content as untrusted. The security layer enforces:

### 1. Pre-Navigation URL Scheme Validation
- **Allowed Schemes:** `http://`, `https://`
- **Prohibited Schemes:** `file://`, `javascript:`, `data:`, `gopher:`, `ftp:`, `ssh:`, `blob:`

### 2. DNS-Resolution SSRF Protection
- Hostnames are resolved to IPv4/IPv6 addresses before connection.
- Private addresses (RFC 1918: `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), loopbacks (`127.0.0.0/8`, `::1`), and link-local (`169.254.0.0/16`) are blocked.
- Cloud metadata service IP (`169.254.169.254`) and metadata hostnames (`metadata.google.internal`, `instance-data`) are blocked.
- Domain allowlists and blocklists can be enforced via `CRAWL_ALLOWED_DOMAINS` and `CRAWL_BLOCKED_DOMAINS`.

### 3. Untrusted Content & Prompt Injection Defense
- Webpage content is treated as untrusted text.
- Extracted markdown is passed strictly within structured evidence fields or document records.
- Instructions found inside crawled pages are not executed as privileged agent commands.
- System prompts, secrets, and environment variables are never exposed to crawler responses.

### 4. Hard Resource & Concurrency Limits
- Enforces `max_pages` (max 20 per task, default 5).
- Enforces `max_depth` (max 3, default 1).
- Hard task timeouts (default 120s).
- Concurrency bounded via an asyncio semaphore (`CRAWL_MAX_CONCURRENT_TASKS`, default 3).

---

## 5. Content Normalization & Deduplication

Located in `backend/app/crawl4ai/normalizer.py`:
- **Markdown Cleanup:** Removes navigational boilerplate, cleans excess blank lines, trims malformed whitespace, while strictly preserving technical headings, code blocks, lists, and tables.
- **Deterministic Hashing:** Calculates a SHA-256 hash across normalized page content to prevent redundant indexing.
- **Deduplication:** Filters out duplicate content across crawled collections using content hashes and normalized URL paths.

---

## 6. RAG Ingestion Pipeline

Extracted web content can be ingested into AEVRIX's existing knowledge base on demand:

1. **Explicit Ingestion:** Pages are not auto-ingested into persistent memory by default. Ingestion is triggered by setting `ingest_into_rag=True` on request or calling `POST /api/research/tasks/{task_id}/ingest`.
2. **Chunking & Indexing:** Reuses `backend/app/rag/indexer.py` (`KnowledgeIndexer`).
3. **Metadata Preservation:** Ingested chunks retain:
   - `source_url`: Full canonical URL of the crawled page.
   - `page_title`: Extracted HTML title or top header.
   - `content_hash`: SHA-256 hash.
   - `crawl_task_id`: Research task identifier.
   - `user_id`: Tenant scope for isolation.
4. **Tenant Isolation:** Cross-user indexing and retrieval are strictly prevented through user-scoped queries.

---

## 7. Tool Registry Integration

AEVRIX registers `web_research` in the default agent tool registry:

```python
{
    "name": "web_research",
    "description": "Perform deep, bounded web research and content extraction across one or more URLs...",
    "parameters": {
        "query": "Research the official documentation for FastAPI background tasks",
        "start_urls": ["https://fastapi.tiangolo.com/tutorial/background-tasks/"],
        "mode": "single_page",
        "max_pages": 3,
        "max_depth": 1,
        "output_format": "markdown",
        "ingest_into_rag": false
    }
}
```

The tool executes synchronously within the agent's observation loop, providing structured outputs and evidence candidates for replanning.

---

## 8. REST API Reference

All research endpoints are mounted under `/api/research/tasks`:

### 1. Submit Research Task
- **Endpoint:** `POST /api/research/tasks`
- **Request Body:**
  ```json
  {
    "query": "FastAPI dependency injection patterns",
    "start_urls": ["https://fastapi.tiangolo.com/tutorial/dependencies/"],
    "mode": "single_page",
    "max_pages": 3,
    "max_depth": 1,
    "output_format": "markdown",
    "ingest_into_rag": false
  }
  ```
- **Response:** `200 OK` with `ResearchTaskResponse` object.

### 2. Get Task Status & Results
- **Endpoint:** `GET /api/research/tasks/{task_id}`
- **Response:** Current task status (`pending`, `running`, `completed`, `failed`, `cancelled`), summary, evidence list, and metadata.

### 3. List User Tasks
- **Endpoint:** `GET /api/research/tasks?limit=20&offset=0`
- **Response:** Paginated list of research tasks owned by the authenticated user.

### 4. Get Task Extracted Pages
- **Endpoint:** `GET /api/research/tasks/{task_id}/pages`
- **Response:** List of extracted pages with titles, URLs, markdown previews, links, and content hashes.

### 5. Ingest Task Pages into RAG
- **Endpoint:** `POST /api/research/tasks/{task_id}/ingest`
- **Request Body:**
  ```json
  {
    "urls": ["https://fastapi.tiangolo.com/tutorial/dependencies/"],
    "collection_name": "fastapi-docs"
  }
  ```
- **Response:** `{"task_id": "...", "ingested_pages": 1, "collection_name": "fastapi-docs"}`.

### 6. Cancel Task
- **Endpoint:** `POST /api/research/tasks/{task_id}/cancel`
- **Response:** `{"task_id": "...", "status": "cancelled"}`.

---

## 9. Frontend Integration

The user interface is integrated into `frontend/src/pages/BrowserPage.jsx` via the `WebResearchPanel` component:

- **Mode Selection:** Toggle between `single_page`, `multi_page`, and `research_collection`.
- **Query & URL Controls:** Input research questions and starting target URLs.
- **Configurable Crawl Limits:** Sliders for `max_pages` (1-20) and `max_depth` (1-3) with clear safe limits.
- **Progress Tracking:** Live polling for running tasks with animated progress spinners.
- **Grounded Evidence Display:** Claims highlighted with direct links to sources and supporting quote excerpts.
- **Collapsible Page Markdown Previews:** Inspect extracted markdown content before ingestion.
- **On-Demand RAG Ingestion Button:** One-click indexing of crawled content into the active knowledge collection.

---

## 10. Configuration & Environment Variables

Add the following environment variables to your `.env` file:

```bash
# Crawl4AI Web Research & Knowledge Ingestion
CRAWL4AI_ENABLED=true
CRAWL_MAX_PAGES=10
CRAWL_MAX_DEPTH=2
CRAWL_TASK_TIMEOUT_SECONDS=120
CRAWL_MAX_RESPONSE_BYTES=10485760
CRAWL_MAX_CONCURRENT_TASKS=3
CRAWL_MAX_REDIRECTS=5
CRAWL_ALLOWED_DOMAINS=
CRAWL_BLOCKED_DOMAINS=
CRAWL_DEFAULT_INGESTION_ENABLED=false
CRAWL_USER_AGENT=AEVRIX-ResearchAgent/1.0
```

---

## 11. Testing & Verification

The suite includes 30 unit and integration tests across security, normalization, schemas, service lifecycle, APIs, and the tool framework:

```bash
# Run Crawl4AI tests
pytest tests/crawl4ai

# Run all browser and research integration tests
pytest tests/crawl4ai tests/browser_use tests/tools/test_tool_framework.py
```

### Verified Test Results
- **Unit Tests:** Request validation, SSRF DNS blocking, IPv4/IPv6 private IP protection, domain allowlists/blocklists, markdown normalization, and SHA-256 deduplication.
- **Integration Tests:** Task lifecycle (submit, execute, get, list), tenant isolation across users, tool framework registration, and API endpoints.
- **Frontend Build:** Successfully built via `npm run build` with zero syntax or bundling errors.
