# AEVRIX

> Understand. Plan. Execute. Verify. Adapt.

**An autonomous AI agent platform built to turn complex objectives into actionable, verifiable outcomes.**

AEVRIX is a full-stack autonomous AI agent platform designed to transform high-level user objectives into executable, verifiable outcomes. Unlike a conventional chatbot that returns a single response to a single prompt, AEVRIX interprets an objective, builds an execution plan, selects and invokes tools, observes results, verifies output, and recovers or replans when steps fail — returning completed work (answers, analysis, files, and reports) instead of just text.

---

![Python](https://img.shields.io/badge/Python-3.14-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688)
![React](https://img.shields.io/badge/React-18-61DAFB)
![Vite](https://img.shields.io/badge/Vite-5-646CFF)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Tests](https://img.shields.io/badge/Tests-pytest-green)

## Table of Contents

- [Overview](#overview)
- [Why AEVRIX?](#why-aevrix)
- [Core Capabilities](#core-capabilities)
- [Use Cases](#use-cases)
- [Agent Execution Model](#agent-execution-model)
- [Architecture](#architecture)
- [RAG & Document Intelligence](#rag--document-intelligence)
- [Multi-Agent Orchestration](#multi-agent-orchestration)
- [Workflow Engine](#workflow-engine)
- [Skills System](#skills-system)
- [Browser Automation](#browser-automation)
- [Web Research & Knowledge Ingestion](#web-research--knowledge-ingestion)
- [Artifact Generation](#artifact-generation)
- [Scheduler & Automation](#scheduler--automation)
- [Long-Running Missions](#long-running-missions)
- [Security Architecture](#security-architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Quick Start](#quick-start)
- [Environment Configuration](#environment-configuration)
- [API Documentation](#api-documentation)
- [Testing](#testing)
- [Production Deployment](#production-deployment)
- [Security Principles](#security-principles)
- [Engineering Design Principles](#engineering-design-principles)
- [Example Mission](#example-mission)
- [Current Scope](#current-scope)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)
- [Project Status](#project-status)

## Overview

AEVRIX is designed around **autonomous task execution** rather than simple question answering. A user states an objective; the system is responsible for the full lifecycle required to complete it.

Execution lifecycle:

```text
Understand
    ↓
Plan
    ↓
Execute
    ↓
Observe
    ↓
Verify
    ↓
Adapt / Recover
    ↓
Complete
```

- **Understand** — parse the objective, resolve context from conversation, memory, and retrieved documents.
- **Plan** — decompose the objective into ordered steps with explicit tool and agent selection.
- **Execute** — invoke tools, agents, workflows, browser actions, and code execution under policy and resource limits.
- **Observe** — capture tool outputs, state changes, and intermediate results.
- **Verify** — run verification and quality gates (including a dedicated verification agent where configured).
- **Adapt / Recover** — retry, replan, or escalate (including human approval where required).
- **Complete** — return a consolidated outcome: answer, analysis, generated files, and execution trace.

To do this, AEVRIX coordinates reasoning, tools, persistent memory, RAG, browser automation, workflows, skills, missions, artifact generation, scheduling, and verification — each implemented as a separate backend subsystem (see [Architecture](#architecture)).

## Why AEVRIX?

A traditional chatbot follows a one-shot pattern:

```text
User
 ↓
Prompt
 ↓
Response
```

AEVRIX follows an execution-oriented pattern:

```text
User Objective
 ↓
Understanding
 ↓
Planning
 ↓
Tool Selection
 ↓
Execution
 ↓
Observation
 ↓
Verification
 ↓
Recovery / Replanning
 ↓
Final Outcome
```

The platform is built for **multi-step objectives** — research tasks, document-grounded answers, file operations, generated reports, scheduled work, and long-running missions — where a single model response is insufficient and intermediate work must be performed, checked, and assembled into a final deliverable.

## Core Capabilities

All capabilities below are implemented in this repository (`backend/app/` + `frontend/src/`).

| Capability | Description |
|---|---|
| Conversational Intelligence | Streaming chat with context management, SSE responses, conversation history, and follow-up handling (`chat`, `conversations`, `intelligence` routes). |
| Planning & Replanning | Plan-first execution with replanning on failure; planning agent, task planner/router, retry budgets, and quality-gated retries. |
| Tool Execution | Tool calling including web search, page fetch, sandboxed Python execution, and file operations under timeout and policy limits. |
| Persistent Memory | User-scoped memory with importance/confidence scoring, semantic recall, consolidation, audit logging, and SQLite / pgvector backends. |
| RAG | Document upload, validation, text extraction, chunking (800 chars / 100 overlap), FastEmbed embeddings (`BAAI/bge-small-en-v1.5`), and semantic retrieval injected into agent context. |
| Multi-Agent Orchestration | Task decomposition and delegation across specialist agents with parallel/sequential execution, approvals, cancellation, aggregation, and verification. |
| Workflows | DAG-based multi-step workflows with dependencies, checkpoints, retries, locks, approvals, and streaming execution events. |
| Skills | Reusable capability units with a registry, built-in system skills seeded at startup, discovery/auto-selection, versioned execution, and audit logging. |
| Browser Automation | Playwright-based sessions: navigate, click, type, scroll, screenshot, download, observe, and goal-driven execution with approvals. |
| Artifact Generation | Generation of PDF, DOCX, XLSX, and PPTX files with validation, verification, metadata, ownership, expiry, and download. |
| Scheduler | Persistent scheduled tasks (one-time, recurring/cron, interval, delayed) with execution history, retries, locks, and user isolation. |
| Long-Running Missions | Persistent multi-step objectives with task graphs, checkpoints, pause/resume, cancellation, deadlines, retries, and adaptive replanning. |
| Security & Sandboxing | Tool gateway, sandboxed code execution (no network by default), SSRF/prompt-injection/file-upload defenses, secret redaction, rate limiting, and audit logging. |
| Authentication | JWT authentication, Google OAuth sign-in, API keys, and role-based access with user isolation. |

> Skill discovery/auto-selection and several advanced behaviors are feature-flagged (see [Environment Configuration](#environment-configuration)) and require an LLM provider to be configured.

## Use Cases

### Research & Analysis

Research a topic, collect web sources, analyze findings, verify results, and produce a structured answer — executed via the research agent, web search/page tools, and the verification agent.

### Document Intelligence

Upload files, extract and chunk their content, retrieve relevant passages semantically, and ground agent responses in project/document context (`/api/files`, `/api/documents`).

### Software Engineering

Analyze code, run sandboxed Python, inspect files, identify issues, and verify results — via the coding/file agents, file tools, and sandboxed execution with CPU/memory/timeout limits.

### Automated Research Report

```text
Research → Analyze → Write → Generate PDF → Validate → Verify
```

Implemented through orchestration + artifact generation: research agents gather content, the writing agent drafts it, the artifact pipeline renders and validates the PDF, and verification checks the output before delivery.

### Long-Running Mission

Execute a multi-step objective with dependent tasks, checkpoints, retries, pause/resume, and recovery — e.g. a multi-stage research-and-report mission tracked under `/api/missions` with SSE progress events.

## Agent Execution Model

1. **Understand** — normalize the objective; load conversation, memory, and retrieved knowledge.
2. **Plan** — produce an ordered plan (planning agent / task planner); route subtasks to specialist agents.
3. **Execute** — run tools and agents within per-turn, per-agent, and per-mission budgets.
4. **Observe** — record outputs, heartbeat/stall signals, and state transitions.
5. **Verify** — score outputs against quality gates; invoke the verification agent where enabled.
6. **Adapt** — retry, replan (bounded replans), request approval, or cancel on unrecoverable failure.
7. **Complete** — aggregate results, persist artifacts/memory, and stream the final outcome.

```mermaid
flowchart TD
    A[User Objective] --> B[Understand]
    B --> C[Plan]
    C --> D[Execute]
    D --> E[Observe]
    E --> F[Verify]
    F --> G{Successful?}
    G -->|Yes| H[Complete]
    G -->|No| I[Recover / Replan]
    I --> D
```

This matches the implemented loop: planning/replanning flags, max steps/retries/timeouts, orchestration executor with verification, and mission replanning are all present in configuration and code.

## Architecture

```mermaid
flowchart TB
    User --> Frontend
    Frontend --> API
    API --> AgentEngine

    AgentEngine --> Planner
    AgentEngine --> Tools
    AgentEngine --> Memory
    AgentEngine --> RAG
    AgentEngine --> Orchestration
    AgentEngine --> Missions
    AgentEngine --> Scheduler
    AgentEngine --> Artifacts
    AgentEngine --> Security

    API --> Database
```

### Frontend

React 18 + Vite user interface (`frontend/src/`): pages, components, API services, context/hooks, and SSE consumers for streaming chat, agent, workflow, mission, and browser events.

### API Layer

FastAPI application (`backend/app/main.py`, `backend/app/api/routes/`) mounted under `/api`, with REST endpoints plus `text/event-stream` (SSE) endpoints for chat, agent runs, orchestration, workflows, missions, browser/computer sessions, skills, and artifact generation. Includes CORS, rate limiting, request IDs, security headers, structured errors, and production middleware (backpressure, metrics).

### Agent Engine

Planning, execution, tool calling, verification, and recovery (`backend/app/agents/`, `backend/app/orchestration/`): agent registry/factory, base agent, planning agent, specialist agents (research, file, writing, verification, coding, data, document, browser, computer, general), task planner/router/graph, executor, aggregator, approvals, and cancellation.

### Intelligence Layer

RAG, document processing, embeddings, retrieval, context management, personalization, and evaluation (`backend/app/intelligence/`, `backend/app/files/`, `backend/app/memory/`): FastEmbed embeddings, chunking, semantic cache, knowledge freshness, safety checks, and feedback.

### Persistence Layer

Database, memory, missions, scheduler state, artifacts, files, and jobs (`backend/app/db/`, `backend/app/memory/`, `backend/app/mission/`, `backend/app/scheduler/`, `backend/app/artifacts/`, `backend/app/jobs/`): SQLAlchemy async models, SQLite (dev) / PostgreSQL + pgvector (prod), Alembic migrations.

### Security Layer

Authentication, authorization, policies, sandboxing, validation (`backend/app/auth/`, `backend/app/security/`): JWT + Google OAuth + API keys, RBAC roles, tool gateway, sandbox, SSRF/prompt-injection/file defenses, secret redaction, rate limits, resource quotas, and audit logging.

## RAG & Document Intelligence

Actual document pipeline:

```text
Document Upload
 ↓
Validation (type, size, signature scan)
 ↓
Text Extraction
 ↓
Chunking (800 chars / 100 overlap)
 ↓
Embeddings (FastEmbed BAAI/bge-small-en-v1.5, 384 dims)
 ↓
Vector Storage (SQLite dev / pgvector prod)
 ↓
Semantic Retrieval
 ↓
Context Injection
 ↓
Agent Response
```

- Upload/ingestion is handled via `/api/files` (upload, preview, search, download) and `/api/documents` (list, query, delete).
- Supported extraction paths in dependencies/code: **PDF** (`pypdf`), **DOCX** (`python-docx`), **XLSX/CSV** (`openpyxl`, `pandas`). Supported inputs are subject to the file validator (size caps, blocked extensions, signature checks).
- OCR is **not** claimed — scanned-image text extraction is not part of the verified pipeline.
- Retrieval is scoped per user/project, with max-chunk and max-token budgets enforced in settings.

## Multi-Agent Orchestration

Implemented in `backend/app/orchestration/` with agents in `backend/app/agents/`:

- **Roles (verified):** `research`, `file`, `writing`, `verification`, `planning`, `general`, `coding`, `data`, `document`, `browser`, `computer` — resolved through the agent registry/factory.
- **Delegation:** task planner + router decompose objectives into subtasks and route them to specialist agents.
- **Coordination:** task graph with dependencies; sequential and parallel execution (bounded by `MAX_CONCURRENT_AGENTS`, `MAX_PARALLEL_SUBTASKS`); human-approval gates with expiry; cancellation support.
- **Execution:** per-agent timeouts, per-task/per-agent tool-call and model-call budgets, heartbeat/stall detection, scheduler tick.
- **Aggregation & verification:** result aggregator plus optional verification agent and quality gates before the final response.

API surface: `/api/tasks` (orchestration) and `/api/agent` (single-agent runs), both with SSE streaming variants.

## Workflow Engine

Implemented in `backend/app/workflows/` and exposed under `/api/workflows` (REST + SSE execution stream).

- Multi-step workflows with named steps and **task dependencies (DAG)** plus sequential execution; parallel subtask execution is supported at the orchestration layer within configured bounds.
- Failure handling: per-step retries, max workflow retries, heartbeat timeouts, checkpointing, and approval steps.
- State tracking: execution records with status, steps, checkpoints, locks (distributed lock TTL), and completion/failure states.
- Scheduler integration: workflows can be triggered on schedules with missed-schedule policies (`skip` / `catch_up` / `run_once`).

```mermaid
flowchart LR
    T[Trigger: manual / schedule] --> W[Workflow]
    W --> S1[Step 1] --> S2[Step 2] --> S3[Step 3]
    S2 -->|fail| R[Retry / Checkpoint]
    R --> S2
    S3 --> V[Verify] --> DONE[Complete]
```

## Skills System

Implemented in `backend/app/skills/` and exposed under `/api/skills` (including SSE execution streams).

- A **skill** is a reusable, versioned capability unit (with metadata, inputs/outputs, and execution logic) that the agent can discover and invoke.
- **Discovery:** registry-backed listing/search with a confidence threshold and optional auto-selection (`ENABLE_SKILL_DISCOVERY`, `ENABLE_SKILL_AUTO_SELECT`).
- **Execution:** bounded execution (timeout, depth, concurrency limits), with execution records and audit logging.
- **Agent interaction:** the agent selects skills during planning/execution; system skills are seeded automatically at backend startup.
- There is no public "marketplace" storefront in this repository — the system is a **registry of installed skills**, not a marketplace.

## Browser Automation

AEVRIX features a two-tier browser automation architecture:

1. **Autonomous Browser Use (Phase 24 — Recommended):** Integrates the [Browser Use](https://github.com/browser-use/browser-use) engine for goal-driven, multi-step natural language web browsing.
   - **Agent Tool Calling:** Planner invokes `browser_use_task` tool directly from `agent.tools.builtin`.
   - **REST API:** `POST /api/browser/tasks` (submit), `GET /api/browser/tasks/{task_id}` (poll/status), `POST /api/browser/tasks/{task_id}/cancel`, and `POST /api/browser/tasks/{task_id}/approve`.
   - **Grounded Results:** Returns final URLs, structured extracts, execution steps, and citations without hallucinating sources.
   - **Security:** Deep SSRF prevention with DNS-resolution checks against RFC 1918, loopback, and cloud metadata (`169.254.169.254`); domain allowlists; prompt-injection defenses; and a non-consequential intent filter preventing unattended financial transactions, purchases, or account creations.
   - **Human Approval:** Consequential actions enter `awaiting_approval` requiring scoped human authorization.
   - **Documentation:** See comprehensive guide at [docs/PHASE_24_BROWSER_USE.md](file:///c:/Alpha/AI%20Agent/docs/PHASE_24_BROWSER_USE.md).

2. **Controlled Playwright Automation (Legacy):** Implemented in `backend/app/browser/` (+ `computer_use/`, `agents/browser_agent.py`) using **Playwright**, exposed under `/api/browser/sessions` (and `/api/computer` for desktop-style sessions).
   - Session lifecycle: create, list, inspect, close; checkpoints and restore.
   - Interaction: click, type, select, scroll, wait-for-condition, file downloads.
   - Security: private-IP navigation blocked by default (`BROWSER_ALLOW_PRIVATE_IPS=false`), domain allow/block lists, approval workflows.

Browser automation requires Playwright browser binaries: `playwright install chromium`.

## Web Research & Knowledge Ingestion

AEVRIX integrates [Crawl4AI](https://github.com/unclecode/crawl4ai) as a dedicated, high-throughput web research and content extraction capability (Phase 2):

- **Dedicated Web Research Pipeline:** Autonomous content extraction from documentation, blogs, and public technical resources without interactive browser overhead.
- **Modes Supported:** Single-page extraction, bounded multi-page BFS crawling, research collections with candidate evidence extraction, and structured field extraction.
- **Content Normalization & Deduplication:** Cleans boilerplate, normalizes Markdown heading hierarchy, and employs deterministic SHA-256 hash deduplication.
- **RAG Knowledge Ingestion:** Connects extracted content directly to AEVRIX's existing RAG system (`KnowledgeIndexer` & `DocumentChunkDB`) on demand with tenant isolation.
- **Grounded Evidence:** Research answers include claim-to-source citations, excerpt verification, and canonical URLs without hallucination.
- **Security & SSRF Protection:** Pre-navigation URL scheme validation, DNS resolution checks against RFC 1918 private IPs, loopback, and cloud metadata (`169.254.169.254`), domain allowlists, and prompt-injection boundary defenses.
- **Documentation:** See comprehensive guide at [docs/PHASE_25_CRAWL4AI_RESEARCH.md](file:///c:/Alpha/AI%20Agent/docs/PHASE_25_CRAWL4AI_RESEARCH.md).

## Artifact Generation

Implemented in `backend/app/artifacts/` and exposed under `/api/artifacts`.

Supported formats (verified via dependencies and code): **PDF** (ReportLab), **DOCX** (`python-docx`), **XLSX** (`openpyxl`), **PPTX** (`python-pptx`).

Pipeline:

```text
Agent Task
 ↓
Content Generation
 ↓
Artifact Creation
 ↓
Validation
 ↓
Verification
 ↓
Storage
 ↓
Download
```

- Artifacts carry IDs, metadata, templates, ownership (user isolation), validation results, and optional expiry.
- Endpoints: `POST /api/artifacts/generate`, `POST /api/artifacts/generate-stream` (SSE), `GET /api/artifacts`, `GET /api/artifacts/templates`, `GET /api/artifacts/{id}`, `GET /api/artifacts/{id}/download`, `POST /api/artifacts/{id}/validate`, `DELETE /api/artifacts/{id}`.
- Size, count, and generation-time limits are enforced (`MAX_*_SIZE_MB`, `MAX_ARTIFACTS_PER_USER`, `MAX_GENERATION_TIME`).
- Key point: AEVRIX produces **structured downloadable files**, not just chat text.

## Scheduler & Automation

Implemented in `backend/app/scheduler/` and exposed under `/api/scheduled-tasks`.

- Schedule types (verified in code/config): **one-time (delayed), interval, and recurring (cron)** — plus condition-based workflow triggers within the workflow engine (`MAX_CONDITION_CHECKS_PER_HOUR`).
- Execution history, retries with backoff, distributed locks/idempotency handling, and task state machine (active/paused/completed/failed).
- User isolation and per-user caps (`MAX_SCHEDULED_TASKS_PER_USER`); concurrent-execution limits; approval expiry for gated tasks.
- The scheduler engine starts with the backend (`SCHEDULER_ENABLED`) and ticks on `SCHEDULER_POLL_INTERVAL`.

## Long-Running Missions

Implemented in `backend/app/mission/` and exposed under `/api/missions` (REST + SSE event stream).

A **mission** is a persistent multi-step objective that survives individual requests:

```text
Mission
├── Research
│   ├── Search
│   ├── Collect Sources
│   └── Analyze
│
├── Generate Report
│
└── Verify Output
```

Verified capabilities:

- Mission creation with objectives, task graph, and dependencies.
- Execution with step/tool/model budgets, heartbeats, and timeouts.
- Checkpoints and recovery (startup recovery + checkpoint restore paths).
- Retries with bounded replanning (`MISSION_MAX_RETRIES`, `MISSION_MAX_REPLANS`).
- Pause/resume, cancellation, deadlines (`MISSION_MAX_RUNTIME`), resource limits, and retention windows.
- Verification and adaptive replanning flags (`MISSION_VERIFICATION_ENABLED`, `MISSION_REPLANNING_ENABLED`).

## Security Architecture

Implemented across `backend/app/security/`, `backend/app/auth/`, middleware in `main.py`, and validators. AEVRIX treats tool execution as a controlled capability rather than unrestricted system access.

Verified controls:

| Area | Implementation |
|---|---|
| Authentication | JWT (register/login/logout/me), Google OAuth (`/api/auth/google`), API keys. |
| Authorization | RBAC roles seeded at startup; admin routes (`/api/admin`); user isolation on files, memories, missions, artifacts, schedules. |
| Action policies | Tool gateway flag, feature flags (multi-agent, workflows, computer use, web search, code execution), approval workflows with expiry. |
| Prompt injection | Prompt-injection defense flag + safety-check endpoint (`/api/intelligence/safety-check`). |
| SSRF | SSRF protection flag; browser/computer domain allow/block lists; private-IP navigation blocked by default. |
| Command injection | Sandboxed Python execution (CPU/memory/timeout caps, network disabled by default); no shell passthrough for agent code. |
| Filesystem isolation | Per-user storage quotas, upload size caps, blocked extensions, file-signature validation, archive extraction limits. |
| Secret protection | Secret redaction flag; API keys never logged; JWT/secret-key configuration required. |
| Rate limiting | In-memory rate limiter (stricter in production for login/register/chat) + notification rate limits. |
| Resource limits | Per-agent/per-mission/per-workflow/per-user quotas; concurrency caps; backpressure rejection (HTTP 503) under load. |
| Auditability | Audit logging flags, request IDs, security-event caps, admin audit-log endpoint. |
| Browser security | Session isolation, action caps, download caps, approval gates. |
| Memory safety | Memory audit logs, write/update caps, retrieval time budgets, retention windows. |

No system can be called "100% secure" — this README makes no such claim. Production deployments must still set strong secrets, restrict CORS, and run behind HTTPS (see [Production Deployment](#production-deployment)).

## Technology Stack

Verified against `backend/requirements.txt`, `frontend/package.json`, `docker-compose.yml`, and backend config.

| Layer | Technology |
|---|---|
| Backend | Python 3.14, FastAPI, Uvicorn |
| Validation / Settings | Pydantic, Pydantic-Settings, python-dotenv |
| Database | SQLite + aiosqlite (dev) / PostgreSQL 16 + asyncpg (prod) |
| ORM / Migrations | SQLAlchemy (async), Alembic |
| API | REST + SSE (`text/event-stream`) |
| Frontend | React 18, Vite 5, React Router 7, Tailwind CSS 3 |
| Auth | JWT, Google OAuth, API keys |
| Embeddings | FastEmbed (`BAAI/bge-small-en-v1.5`); pgvector backend for production |
| Document processing | pypdf, python-docx, openpyxl, pandas, filetype |
| Artifact generation | ReportLab (PDF), python-docx (DOCX), openpyxl (XLSX), python-pptx (PPTX), matplotlib |
| Browser automation | Playwright |
| HTTP / LLM client | httpx, openai (OpenAI-compatible; default Groq endpoint) |
| Testing | pytest, pytest-asyncio |
| Deployment | Docker, Docker Compose, Nginx (frontend image) |

## Project Structure

Actual top-level layout (abridged; generated files, caches, and `node_modules` omitted):

```text
AEVRIX/
├── agent/                  # Standalone agent entry points / helpers
├── backend/
│   ├── app/
│   │   ├── agents/         # Agent registry, factory, base + specialists
│   │   ├── api/routes/     # FastAPI routers (auth, chat, agent, tasks, ...)
│   │   ├── artifacts/      # PDF/DOCX/XLSX/PPTX generation + validation
│   │   ├── auth/           # JWT, OAuth, RBAC, API keys
│   │   ├── browser/        # Playwright browser automation
│   │   ├── computer_use/   # Desktop-style session automation
│   │   ├── core/           # Settings, logging
│   │   ├── db/             # Models, session, init
│   │   ├── evaluation/     # Quality gates, verification, reflection
│   │   ├── files/          # Upload, validation, extraction
│   │   ├── intelligence/   # RAG, context, routing, personalization
│   │   ├── jobs/           # Background job system + dead-letter queue
│   │   ├── memory/         # Persistent memory + pgvector/sqlite backends
│   │   ├── mission/        # Long-running mission engine
│   │   ├── notifications/  # Notification delivery
│   │   ├── orchestration/  # Multi-agent planner/router/executor
│   │   ├── production/     # Metrics, workers, locks, recovery, backpressure
│   │   ├── scheduler/      # Scheduled-task engine
│   │   ├── schemas/        # Pydantic schemas
│   │   ├── security/       # Tool gateway, sandbox, SSRF/prompt defenses
│   │   ├── services/       # Shared services
│   │   ├── skills/         # Skill registry + built-in skills
│   │   └── workflows/      # Workflow DAG engine
│   ├── alembic/            # DB migrations
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── services/       # API clients
│       ├── context/        # React context providers
│       ├── hooks/
│       └── utils/
├── tests/                  # pytest suite (agent, api, security, RAG, missions, ...)
├── docs/                   # Phase reports, architecture, security, deployment guides
├── docker-compose.yml
├── run_agent.py
└── README.md
```

## Quick Start

### Prerequisites

- **Python 3.14** (verified in this environment) + `pip` + `venv`
- **Node.js 18+** and `npm` (Vite 5 + React 18 frontend)
- **Docker + Docker Compose** (only required for the containerized production path)
- **LLM API key** — required for real agent execution; without it the backend falls back to mock behavior. Default configuration targets an OpenAI-compatible endpoint (Groq).
- **Playwright browsers** — required only for browser automation (`playwright install`).
- **Google OAuth credentials** — required only if using Google sign-in.

### Clone Repository

```bash
git clone <repository-url>
cd AEVRIX
```

### Backend Setup

Windows (PowerShell):

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
# Edit .env and set LLM_API_KEY and JWT_SECRET / SECRET_KEY
python -m uvicorn backend.app.main:app --reload --port 8000
```

Linux / macOS:

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set LLM_API_KEY and JWT_SECRET / SECRET_KEY
python -m uvicorn backend.app.main:app --reload --port 8000
```

Notes:

- Run from the **repository root** pattern shown above is also used (`backend.app.main:app`), matching `main.py`'s `sys.path` handling — do not `cd` into `backend/app` to launch.
- Database defaults to SQLite (`nova.db`) for development; set `DATABASE_URL` for PostgreSQL.
- Playwright (browser automation only): `playwright install chromium` (or `python -m playwright install chromium`).

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The Vite dev server proxies `/api` to `http://localhost:8000` (see `frontend/vite.config.js`).

### Development URLs

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| API Docs (dev only) | http://localhost:8000/docs |
| Health | http://localhost:8000/api/health |
| Root status | http://localhost:8000/health |

> `/docs` and `/redoc` are only mounted when `DEBUG=true` or `APP_ENV=development`.

## Environment Configuration

Settings are loaded via Pydantic-Settings from `.env` (`backend/.env.example` and root `.env.example` are the source of truth). Key variables:

```env
# App
APP_ENV=development
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=false

# Database (SQLite default; PostgreSQL for production)
DATABASE_URL=sqlite+aiosqlite:///./nova.db

# Security (REQUIRED — change before any shared/production use)
JWT_SECRET=your_secret_here
SECRET_KEY=your_secret_here

# LLM (REQUIRED for real execution)
LLM_PROVIDER=openai
LLM_API_KEY=your_api_key_here
LLM_MODEL=openai/gpt-oss-20b
LLM_BASE_URL=https://api.groq.com/openai/v1

# CORS
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Memory / embeddings
MEMORY_BACKEND=sqlite
EMBEDDING_PROVIDER=fastembed

# Web search (optional)
SEARCH_PROVIDER=duckduckgo
SEARCH_API_KEY=

# Feature flags
ENABLE_MULTI_AGENT=true
ENABLE_WORKFLOWS=true
ENABLE_COMPUTER_USE=true
ENABLE_WEB_SEARCH=true
ENABLE_CODE_EXECUTION=true

# Google OAuth (only required for Google sign-in)
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=

# Browser Use Integration (Phase 24)
BROWSER_USE_ENABLED=true
BROWSER_USE_MODEL=
BROWSER_USE_HEADLESS=true
BROWSER_USE_MAX_STEPS=10
BROWSER_USE_TIMEOUT_SECONDS=180.0
BROWSER_USE_MAX_CONCURRENT_TASKS=3
BROWSER_USE_ALLOWED_DOMAINS=

# Crawl4AI Web Research & Knowledge Ingestion (Phase 2)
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

- **Required:** `LLM_API_KEY` (real agent behavior), `JWT_SECRET` + `SECRET_KEY` (auth security).
- **Optional:** `SEARCH_API_KEY`, Google OAuth credentials, PostgreSQL `DATABASE_URL`, `MEMORY_BACKEND=pgvector` for production.
- Full tuning surface (budgets, timeouts, quotas, scheduler/mission/worker limits) lives in `backend/app/core/config.py` — see that file before changing defaults.

## API Documentation

Base path: `/api`. All routers below are registered in `backend/app/api/routes/__init__.py`. Several endpoints offer SSE (`text/event-stream`) variants for streaming progress.

| Area | Prefix | Highlights |
|---|---|---|
| Health | `/api/health`, `/health` | Liveness/readiness checks; root `/` status. |
| Authentication | `/api/auth` | `POST /register`, `POST /login`, `POST /logout`, `POST /google`, `GET /me`, API keys. |
| Chat | `/api/chat` | Streaming chat completion (SSE). |
| Conversations | `/api/conversations` | Create/list/get/update/delete conversations. |
| Agent | `/api/agent` | Single-agent run + status (SSE supported). |
| Orchestration | `/api/tasks` | Multi-agent task submit/stream/status (SSE). |
| Intelligence | `/api/intelligence` | `/context`, `/search`, `/route`, `/plan`, `/personalize`, `/safety-check`, `/feedback`, `/stats`, `/dashboard`. |
| Files | `/api/files` | `POST /upload`, list/get/preview/search/download/delete. |
| Documents / RAG | `/api/documents` | List/get/delete, `POST /query` (semantic retrieval). |
| Memory | `/api/*memory*` | List/create/search/forget memory entries. |
| Workflows | `/api/workflows` | CRUD + execute/stream (SSE). |
| Skills | `/api/skills` | Registry, install/enable, execute + stream (SSE). |
| Browser | `/api/browser` | Autonomous tasks (`/tasks`, submit/poll/cancel/approve); Playwright sessions (`/sessions`, navigate/click/type/observe). |
| Web Research | `/api/research` | Crawl4AI tasks (`/tasks`, submit/poll/cancel), extracted pages (`/tasks/{id}/pages`), RAG ingestion (`/tasks/{id}/ingest`). |
| Computer use | `/api/computer` | Sessions lifecycle, actions, checkpoints, verification/recovery. |
| Artifacts | `/api/artifacts` | Generate/list/templates/get/download/validate/delete + SSE generation. |
| Missions | `/api/missions` | Mission CRUD, pause/resume/cancel, event stream (SSE). |
| Scheduler | `/api/scheduled-tasks` | Scheduled-task CRUD + execution history. |
| Projects | `/api/projects` | Project-scoped documents/entities. |
| Notifications | `/api/notifications` | Notification listing/delivery. |
| Evaluation | `/api/*evaluation*` | Quality/evaluation scores and reports. |
| Usage/Admin | `/api/usage`, `/api/admin` | Usage stats; admin users + audit logs. |
| Production | `/api/production` | Metrics, workers, locks, health (prod ops). |

Interactive docs (development only): `http://localhost:8000/docs`.

## Testing

Framework: **pytest** + **pytest-asyncio** (`backend/requirements.txt`). The suite under `tests/` covers agents, orchestration, workflows, skills, memory, intelligence/RAG, files, browser/computer use, Crawl4AI web research (`tests/crawl4ai`), Browser Use (`tests/browser_use`), deployment configuration (`tests/deployment`), jobs, sandbox/security, artifacts, scheduler, missions, and API phases (including `test_phase14`–`test_phase23` and artifact idempotency/download tests).

```bash
# From the repository root (or with the backend venv active)
pytest

# Deployment configuration & pre-flight checks
pytest tests/deployment
python -m backend.app.core.validate_env
```

Useful variants:

```bash
pytest tests/ -q
pytest tests/test_phase23.py -q
pytest tests/test_artifact_idempotency.py tests/test_artifact_download.py -q
```

No test counts or coverage percentages are claimed here — run the suite to get current numbers for your environment.

## Production Deployment

Supported production deployment via **Coolify** and Docker Compose (verified via `docker-compose.yml`, `docker-compose.coolify.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx.conf`, and `docs/PHASE_26_COOLIFY_DEPLOYMENT.md`):

- **Architecture:** `postgres` (PostgreSQL 16 + pgvector, internal only) + `backend` (FastAPI, non-root `aevrix:1000`) + `frontend` (Nginx-served SPA with SSE proxying) + optional `worker` (isolated background task executor).
- **Coolify Deployment:** Native Docker Compose integration via `docker-compose.coolify.yml` or `docker-compose.yml` with automated Let's Encrypt TLS through Traefik.
- **Database:** PostgreSQL via `DATABASE_URL=postgresql+asyncpg://...`; pgvector memory backend (`MEMORY_BACKEND=pgvector`).
- **Internal Security:** Zero public database exposure; private bridge network (`aevrix_internal`); non-root execution; pre-flight secret validation.
- **Workers/jobs:** Built-in worker pool + background job system with retries, visibility timeouts, and dead-letter queue.
- **Storage:** Named persistent volumes (`postgres_data`, `aevrix_data`, `aevrix_logs`).
- **Backups & Recovery:** Automated backup and restore tooling (`scripts/backup.py`, `scripts/restore.py`) with SHA-256 integrity checksums and rotation.
- **Operational concerns covered in code:** Startup recovery, graceful shutdown with request draining, distributed locks, quotas/backpressure, structured logging + metrics, readiness/health endpoints.

```bash
cp .env.example .env
# Set POSTGRES_PASSWORD, JWT_SECRET, SECRET_KEY, LLM_API_KEY, ...
# Validate configuration pre-flight:
python -m backend.app.core.validate_env

# Deploy with Docker Compose:
docker compose up --build -d
```

Then open the frontend port (default `80` via `FRONTEND_PORT`) and verify backend health at `http://<host>:8000/api/health`. See comprehensive guide at [docs/PHASE_26_COOLIFY_DEPLOYMENT.md](file:///c:/Alpha/AI%20Agent/docs/PHASE_26_COOLIFY_DEPLOYMENT.md) for step-by-step Coolify setup.

## Security Principles

- Least privilege — agents receive only the tools and scopes a task requires.
- Explicit tool permissions — feature flags, tool gateway, and approval gates for sensitive actions.
- User isolation — all persistent state (files, memory, missions, artifacts, schedules) is user-scoped.
- Input validation — Pydantic schemas plus file-type/size/signature checks and archive limits.
- Secret protection — redaction in logs, secrets via environment, keys never logged.
- Sandboxed execution — CPU/memory/timeout caps with network disabled by default.
- Safe file handling — upload scanning flags, blocked extensions, extraction-size caps.
- SSRF protection — private-IP blocking, domain allow/block lists.
- Prompt-injection defense — safety checks and layered validation around untrusted content.
- Resource limits — per-user/per-task quotas and concurrency caps.
- Auditability — audit logs, request IDs, and admin-visible security events.

## Engineering Design Principles

### Outcome-Oriented

Focus on completing objectives instead of producing isolated responses.

### Verifiable

Important operations pass through validation, quality gates, and verification agents where supported.

### Recoverable

Execution can retry, checkpoint, recover, or replan within explicit budgets when supported.

### Modular

Capabilities are separated into tools, skills, services, agents, and subsystems with clear ownership.

### Secure by Design

External actions are controlled through policies, approvals, sandboxing, and validation.

### Observable

Long-running execution exposes state and SSE events (chat, tasks, workflows, missions, browser, skills, artifacts) where implemented.

## Example Mission

```text
User:

"Research current AI agent frameworks, compare them,
create a professional PDF report with references,
and verify the generated document."

AEVRIX:

1. Understand objective
2. Build execution plan
3. Research information (research agent + web search)
4. Collect sources
5. Analyze findings
6. Generate report (writing agent → artifact pipeline → PDF)
7. Validate PDF (artifact validation endpoint)
8. Verify output (verification agent / quality gates)
9. Return artifact (metadata + download link)
```

Every step above maps to an implemented subsystem: orchestration, browser/search tools, skills, artifact generation/validation, and mission-tracked execution.

## Current Scope

Current development focuses on reliable autonomous task execution, tool orchestration, persistent state, document intelligence, artifact generation, scheduled execution, long-running missions, and controlled tool access — delivered as a FastAPI backend, React frontend, background workers, and a Docker Compose production stack.

## Limitations

- **LLM provider required:** without `LLM_API_KEY`, the backend logs a warning and falls back to mock behavior — real planning/execution needs a configured provider.
- **Docs UI is dev-only:** `/docs` and `/redoc` are disabled in production mode.
- **SQLite is for development:** concurrent/production workloads should use PostgreSQL (+ pgvector for memory).
- **Browser automation needs a browser runtime:** Playwright browsers must be installed; automation behavior depends on the target site and environment.
- **External integrations require configuration:** web search providers, Google OAuth, and S3 storage only work when their credentials/settings are provided.
- **OCR is not part of the verified pipeline:** scanned-image-only documents may not yield text.
- **Production needs hardening:** strong secrets, restricted CORS, HTTPS reverse proxy, backups, and secret management are operator responsibilities.

## Roadmap

### Completed

Implemented and verifiable in this repository: streaming chat + conversations, planning/replanning, tool execution with sandboxing, persistent memory (SQLite/pgvector), RAG + document intelligence, multi-agent orchestration, DAG workflows, skills registry with built-in skills, Playwright browser automation + computer-use sessions, PDF/DOCX/XLSX/PPTX artifact generation with validation, scheduler, long-running missions with checkpoints/recovery, JWT + Google OAuth + RBAC, security controls (SSRF/prompt-injection/file defenses, secret redaction, rate limiting, audit logging), background workers/jobs, metrics/backpressure/recovery, Docker Compose production stack, and a pytest suite.

### Future Improvements

- Additional model providers and embedding backends.
- More external integrations (search, storage, notification channels).
- Improved agent evaluation harnesses and regression benchmarks.
- Advanced observability (distributed tracing exporters, dashboards).
- Additional execution backends for sandboxing at scale.
- Multimodal inputs (image/audio understanding).
- More robust long-horizon browser automation and recovery.

## Documentation

The `docs/` directory is the detailed reference (73 files at time of writing). Start here:

- Architecture: `docs/architecture.md`, `docs/agent-engine.md`, `docs/MULTI_AGENT_ARCHITECTURE.md`
- API: `docs/api.md`
- RAG & memory: `docs/rag.md`, `docs/hybrid-rag.md`, `docs/memory.md`, `docs/documents.md`
- Workflows/missions/scheduler: `docs/workflows.md`, `docs/missions.md`, `docs/scheduler.md`
- Skills: `docs/skills.md`
- Browser: `docs/browser.md`, `docs/browser-automation.md`, `docs/computer-use.md`
- Artifacts: `docs/artifacts.md`
- Security: `docs/security.md`, `docs/PHASE_22_SECURITY.md`, `docs/THREAT_MODEL.md`, `docs/SECURITY_MATRIX.md`
- Deployment/production: `docs/deployment.md`, `docs/PHASE_23_PRODUCTION.md`, `docs/RELEASE_CHECKLIST.md`
- Development/testing: `docs/testing.md`, `docs/troubleshooting.md`, `docs/roadmap.md`

## Contributing

There is no `CONTRIBUTING.md` in this repository and no public contribution process is documented. The project is currently maintained privately — contact the repository owner for access or contribution questions.

## License

No `LICENSE` file is present in the repository. All rights reserved — private project. Do not redistribute or use this code beyond its authorized scope without permission from the owner.

## Project Status

AEVRIX is under active development, with the core autonomous execution platform implemented across agent orchestration, memory, RAG, workflows, skills, browser automation, artifacts, scheduling, missions, and security — backed by a production readiness layer (workers, jobs, locks, metrics, recovery) and a broad pytest suite.

---

AEVRIX is designed as an execution-oriented AI platform: users provide objectives, while the system coordinates reasoning, tools, memory, verification, and recovery to produce actionable outcomes.

> Understand. Plan. Execute. Verify. Adapt.
