# NOVA Agent — Phase 1 & System Architecture

## 1. Executive Summary

**NOVA Agent** is an autonomous AI assistant platform designed from first principles with a decoupled, layered architecture. Phase 1 establishes the foundational infrastructure: a high-performance asynchronous FastAPI backend, pure Python Agent orchestration layer with pluggable LLM providers, relational session persistence via SQLAlchemy (SQLite/PostgreSQL), real-time Server-Sent Events (SSE) streaming, and a responsive React frontend.

---

## 2. Phase 1 Data Flow

```text
User Input
   │
   ▼
React Frontend (Vite + Tailwind CSS)
   │ (POST /api/chat/stream - SSE Request)
   ▼
FastAPI Application (Routing, CORS, Error Handling)
   │
   ▼
Chat Service (Session Validation, DB Persistence)
   │
   ▼
NovaAgent Core (agent/core/agent.py)
   │
   ▼
LLMProvider Abstraction (agent/models/base.py)
   │
 ┌─┴───────────────┬────────────────┐
 │                 │                │
OpenAIProvider   MockProvider  FutureProvider
 │                 │                │
 └─────────────────┼────────────────┘
                   │
                   ▼ (Token Stream / Async Generator)
            FastAPI StreamingResponse
                   │
                   ▼ (text/event-stream SSE)
            React State & Markdown UI
                   │
                   ▼
            User Visual Feedback
```

---

## 3. Layer Separation & Responsibilities

### 3.1. Agent Core (`agent/`)
- **Isolation**: Pure Python, zero dependencies on FastAPI, HTTP frameworks, or specific database ORMs.
- **Message Protocol**: Structured `Message` models with `Role` (`user`, `assistant`, `system`) and metadata.
- **Provider Abstraction**: Abstract `LLMProvider` contract requiring `generate()` and `stream()` methods.
- **Pluggability**: Seamlessly interchange `OpenAIProvider`, `MockProvider`, and future LLM engines without touching business logic or frontend code.

### 3.2. Backend API (`backend/`)
- **FastAPI Layer**: Exposes RESTful endpoints for health check, conversation lifecycle (create, read, list, rename, delete), and SSE token streaming.
- **Persistence Layer**: Async SQLAlchemy models (`Conversation`, `Message`) with foreign keys, index optimization, and cascade deletion.
- **Service Layer**: Decoupled `ConversationService` and `ChatService` managing database transactions and state synchronization.
- **Observability**: Structured JSON logging with request timing and automated secret sanitization.

### 3.3. Frontend Interface (`frontend/`)
- **React 18 + Vite**: Componentized architecture using modern hooks and context.
- **Sidebar Navigation**: Real-time conversation list, dynamic time grouping (*Today*, *Yesterday*, *Previous 7 Days*, *Older*), search filtering, inline renaming, and deletion confirmation modal.
- **Chat Experience**: Dynamic Markdown rendering, syntax-highlighted code blocks with one-click copy, streaming cursor effects, multi-line auto-expanding textarea, and error toasts.

---

## 4. Multi-Phase Evolutionary Roadmap

Phase 1 provides the core foundation. The architecture is explicitly designed to scale into the remaining phases without rewrites:

```text
                  NOVA
                   │
        ┌──────────┴──────────┐
        │                     │
     Agent Core             Memory
        │                     │
     Planner              Retrieval
        │
     Tool Router
        │
 ┌──────┼──────┬───────┐
 │      │      │       │
Web   Browser Python  Files
 │      │      │       │
 └──────┴──────┴───────┘
              │
          Reflection
              │
        Self Evaluation
              │
          Subagents
              │
          Scheduler
```

- **Phase 1 (Completed)**: Foundation & Working AI Chat (FastAPI, React, SSE, Database, Decoupled Agent Core, Unit/Integration Tests, Docker).
- **Phase 2**: Tool Calling Framework (Function schema definition, tool registry, validation).
- **Phase 3**: Agent Loop & Multi-Step Planning (Goal decomposition, ReAct / Plan-and-Solve cycles).
- **Phase 4**: Web Search & Browser Automation (Live web grounding, Puppeteer/Playwright headless tools).
- **Phase 5**: File & Code Execution Tools (Sandboxed Python interpreter, workspace filesystem manipulation).
- **Phase 6**: Hierarchical Memory System (Short-term buffer, vector database embeddings, semantic retrieval).
- **Phase 7**: Reflection & Self-Evaluation (Critique loop, error correction, output validation).
- **Phase 8**: Dynamic Skills System (Modular skill loader and user customizations).
- **Phase 9**: Subagents & Delegation (Hierarchical agent orchestration, specialized worker agents).
- **Phase 10**: Background Automation & Scheduling (Cron jobs, async event queues).
- **Phase 11**: Sandboxing, Security & Policy Enforcement (Safe code isolation, permission guards).
- **Phase 12**: Multi-Tenant Production Deployment & Telemetry (Observability, quotas, distributed clustering).
