# NOVA Agent — Phase 6: Persistent Memory, Knowledge Retrieval & Personalization

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18+-61DAFB?logo=react&logoColor=black)](https://reactjs.org/)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4+-38B2AC?logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **NOVA Agent** is an autonomous AI assistant platform designed to scale into reasoning, planning, tool execution, persistent memory, reflection, and subagent delegation.
>
> **Phase 1** establishes the clean, modular foundation: a fully decoupled Python Agent core, pluggable LLM providers, an asynchronous FastAPI backend with database session persistence, real-time Server-Sent Events (SSE) token streaming, and a modern React chat interface.

---

## Architecture Overview

```text
User
  ↓
React Frontend (Vite + Tailwind CSS + Lucide)
  ↓ [Server-Sent Events (SSE) POST /api/chat/stream]
FastAPI Application Layer
  ↓
Chat Service & Repositories (Async SQLAlchemy - SQLite / PostgreSQL)
  ↓
NovaAgent Core (agent/core/agent.py)
  ↓
LLMProvider Abstraction (OpenAIProvider, MockProvider)
  ↓
Token Stream → SSE Response → React Live Markdown Rendering
```

---

## Key Features

- **Decoupled Agent Core**: The `NovaAgent` class is completely isolated from HTTP and database logic, ready for Phase 2+ tool routing and planning algorithms.
- **Provider Abstraction**: Easily switch between `OpenAIProvider`, `MockProvider` (offline/test mode), and future providers (Anthropic, Gemini, local models).
- **Server-Sent Events (SSE)**: Ultra-smooth real-time token streaming with automatic database persistence upon completion.
- **Session Management**: Full conversation lifecycle — create, search/filter, rename, delete, and view message history with time grouping (*Today*, *Yesterday*, *Previous 7 Days*, *Older*).
- **Modern UI / UX**:
  - Dark-mode developer aesthetic with custom scrollbars and subtle glowing accents.
  - Full Markdown rendering with syntax-highlighted code blocks and one-click copy buttons.
  - Multi-line auto-expanding textarea with `Enter` to send and `Shift+Enter` for newlines.
  - Structured error banners and user-friendly fallback messaging.
- **Async Database Persistence**: Asynchronous SQLAlchemy with automatic schema migrations supporting SQLite locally and PostgreSQL in production.
- **100% Test Coverage**: Full suite of pytest tests for the backend API, conversations, streaming, and the agent layer.
- **Docker Ready**: Pre-configured `docker-compose.yml` with multi-stage backend, frontend, and PostgreSQL services.

---

## Project Structure

```text
NOVA-Agent/
│
├── frontend/                     # Modern React + Vite Frontend
│   ├── public/                   # Static assets & favicon
│   ├── src/
│   │   ├── components/
│   │   │   ├── Chat/             # ChatWindow, MessageList, MessageBubble, MessageInput, CodeBlock
│   │   │   ├── Sidebar/          # Sidebar, ConversationItem, NewChatButton
│   │   │   └── common/           # Modal, Toast
│   │   ├── pages/                # ChatPage layout
│   │   ├── services/             # API client & SSE streaming parser
│   │   ├── hooks/                # useChat, useConversations
│   │   ├── context/              # ChatContext state provider
│   │   ├── utils/                # Date formatting & grouping
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css             # Tailwind directives & markdown styling
│   ├── package.json
│   ├── vite.config.js
│   └── tailwind.config.js
│
├── backend/                      # Asynchronous FastAPI Backend
│   ├── app/
│   │   ├── main.py               # FastAPI application, CORS, error handlers
│   │   ├── api/
│   │   │   └── routes/           # health, conversations, chat endpoints
│   │   ├── core/                 # Config & structured logging
│   │   ├── db/                   # Database engine, models, repositories
│   │   ├── schemas/              # Pydantic validation schemas
│   │   └── services/             # ConversationService & ChatService
│   ├── requirements.txt
│   ├── .env.example
│   └── Dockerfile
│
├── agent/                        # Pure Python Agent Core (Decoupled)
│   ├── core/
│   │   ├── agent.py              # NovaAgent orchestrator
│   │   └── message.py            # Message dataclass & Role enum
│   └── models/
│       ├── base.py               # LLMProvider abstract base class & custom exceptions
│       └── providers/
│           ├── openai_provider.py# OpenAI async provider implementation
│           └── mock_provider.py  # Zero-config mock provider for tests/offline dev
│
├── tests/                        # Automated Pytest Suite
│   ├── conftest.py               # Async client & in-memory test DB fixtures
│   ├── backend/                  # Health, conversations, chat SSE tests
│   └── agent/                    # NovaAgent & provider unit tests
│
├── docs/
│   └── architecture.md           # Deep dive into system architecture & roadmap
│
├── .gitignore
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## Quick Start Guide

### Prerequisites
- Python 3.11+
- Node.js 18+ and npm
- (Optional) Docker & Docker Compose

---

### Option 1: Running Locally

#### 1. Setup Backend
```bash
# Navigate to project root
cd "c:\Alpha\AI Agent"

# Install Python dependencies
pip install -r backend/requirements.txt

# Create environment file
cp .env.example .env

# Run FastAPI backend with live reload
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
The backend API will be live at `http://localhost:8000`.
- Interactive Swagger UI: `http://localhost:8000/docs`
- ReDoc UI: `http://localhost:8000/redoc`

#### 2. Setup Frontend
```bash
# In a new terminal, navigate to frontend
cd frontend

# Install dependencies
npm install

# Start Vite dev server
npm run dev
```
Open `http://localhost:5173` in your browser.

---

### Option 2: Running with Docker Compose

Run the complete multi-container setup (Frontend, Backend, PostgreSQL) with a single command:

```bash
docker-compose up --build
```
- Web Application: `http://localhost:5173` or `http://localhost`
- Backend API: `http://localhost:8000`

---

## Configuration & Environment Variables

Configure your environment in `.env`:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `APP_ENV` | `development` | Environment mode (`development` / `production`) |
| `APP_HOST` | `0.0.0.0` | Backend bind host |
| `APP_PORT` | `8000` | Backend bind port |
| `DATABASE_URL` | `sqlite+aiosqlite:///./nova.db` | Database URL (SQLite or PostgreSQL) |
| `LLM_PROVIDER` | `mock` | LLM provider: `openai` or `mock` |
| `LLM_API_KEY` | *(empty)* | OpenAI API Key (required when `LLM_PROVIDER=openai`) |
| `LLM_MODEL` | `gpt-4o-mini` | Model name to use |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed CORS origins for browser security |
| `MAX_AGENT_STEPS` | `15` | Maximum iterations per autonomous agent task |
| `MAX_TOOL_CALLS_PER_TURN` | `10` | Maximum tool invocations per turn |
| `MAX_RETRIES_PER_ACTION` | `2` | Maximum retry attempts per failed action |
| `AGENT_TIMEOUT_SECONDS` | `120.0` | Maximum execution time in seconds per task |
| `ENABLE_PLANNING` | `true` | Enable autonomous goal decomposition |
| `ENABLE_REPLANNING` | `true` | Enable dynamic error adaptation and replanning |
| `SEARCH_PROVIDER` | `duckduckgo` | Web search provider: `duckduckgo`, `mock`, or `tavily` |
| `SEARCH_API_KEY` | *(empty)* | API key for search provider (e.g. Tavily) |
| `MAX_SEARCH_RESULTS` | `10` | Maximum results returned per search query |
| `MAX_BROWSER_ACTIONS` | `30` | Safety limit of browser actions per task |
| `WEB_CACHE_TTL_SECONDS` | `300.0` | In-memory TTL cache duration for web data |

| `MEMORY_ENABLED` | `true` | Enable/disable persistent memory system globally |
| `MEMORY_BACKEND` | `sqlite` | Vector backend: `sqlite` (dev) or `pgvector` (production) |
| `MAX_MEMORIES_PER_RECALL` | `8` | Maximum memory entries injected per context window |
| `MEMORY_MIN_IMPORTANCE` | `0.60` | Minimum importance score required to store a memory |
| `EMBEDDING_PROVIDER` | `mock` | Embedding backend: `mock` (tests) or `fastembed` (local) |
| `EMBEDDING_MODEL` | `BAAI/bge-small-en-v1.5` | FastEmbed ONNX model used for vector embeddings |
| `EMBEDDING_DIMENSIONS` | `384` | Vector dimensions (must match the chosen model) |
| `MAX_DOCUMENT_CHUNKS` | `8` | Maximum knowledge base chunks recalled per query |

> [!TIP]
> With `LLM_PROVIDER=mock`, you can immediately run and test the complete application without providing an external API key.

---

## REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health status check |
| `POST` | `/api/conversations` | Create a new conversation session |
| `GET` | `/api/conversations` | List recent conversations |
| `GET` | `/api/conversations/{id}` | Get conversation metadata and message history |
| `PATCH` | `/api/conversations/{id}` | Rename conversation title |
| `DELETE` | `/api/conversations/{id}` | Delete conversation and its messages |
| `POST` | `/api/chat/stream` | Send message and receive SSE token/agent event stream |
| `POST` | `/api/chat?stream=false` | Send message and receive complete response JSON |
| `POST` | `/api/agent/{task_id}/cancel` | Cancel in-flight autonomous agent task |
| `GET` | `/api/agent/{task_id}` | Get full task details, plan, and observations |
| `GET` | `/api/agent/{task_id}/steps` | Get ordered execution steps for a task |
| `GET` | `/api/memory` | List stored memories (filter by type, status) |
| `POST` | `/api/memory` | Manually create a new memory entry |
| `GET` | `/api/memory/search` | Hybrid semantic+keyword memory search |
| `GET` | `/api/memory/{id}` | Get a single memory entry by ID |
| `PATCH` | `/api/memory/{id}` | Update memory content or importance |
| `DELETE` | `/api/memory/{id}` | Soft-delete a memory entry |
| `GET` | `/api/settings/memory` | Get current memory settings for user |
| `PATCH` | `/api/settings/memory` | Update memory settings (enable/disable, thresholds) |

---

## Running Automated Tests

Run the complete backend and agent test suite:

```bash
python -m pytest tests/ -v
```

---

## Multi-Phase Roadmap Status

- [x] **Phase 1**: Foundation & Working AI Chat (FastAPI, React, SSE, SQLite/PostgreSQL persistence).
- [x] **Phase 2**: Tool Calling Framework & Schema Validation (Calculator, Current Time, Text Stats).
- [x] **Phase 3**: Autonomous Agent Loop, Multi-Step Planning & Dynamic Replanning.
- [x] **Phase 4**: Web Search & Headless Browser Automation (Live web grounding, SSRF protection, citations, browser sessions).
- [x] **Phase 5**: Files, Documents, Python & Sandboxed Code Execution (Multi-format extraction, static AST policy, sterile runner, chart artifacts, 316 tests).
- [x] **Phase 6**: Persistent Memory, Knowledge Retrieval & Personalization (Hybrid vector+keyword retrieval, secret detection, 35 memory tests).
- [ ] **Phase 7**: Self-Critique, Reflection & Output Evaluation
- [ ] **Phase 8**: Dynamic Skills Framework
- [ ] **Phase 9**: Subagents & Hierarchical Task Delegation
- [ ] **Phase 10**: Background Jobs & Cron Scheduling
- [ ] **Phase 11**: Sandboxing, Security & Policy Enforcement
- [ ] **Phase 12**: Multi-Tenant Production Telemetry & Deployment

