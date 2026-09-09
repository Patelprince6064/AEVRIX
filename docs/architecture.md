# Architecture Overview

## System Architecture

AEVRIX follows a layered architecture with clear separation of concerns:

```
┌─────────────────────────────────────────────────┐
│                   Frontend                       │
│        React 18 + Vite + Tailwind CSS            │
│   ChatPage │ MemoryPage │ SkillsPage │ ...       │
└──────────────────────┬──────────────────────────┘
                       │ HTTP / SSE
┌──────────────────────┴──────────────────────────┐
│                  API Layer                        │
│          FastAPI + CORS + Rate Limiting           │
│   /api/auth  /api/chat  /api/missions  ...       │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────┐
│              Service Layer                        │
│  ChatService │ MemoryService │ MissionService    │
│  AuthService │ SkillService  │ SchedulerEngine   │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────┐
│            Core Engine Layer                      │
│  Orchestrator │ WorkflowEngine │ AgentRegistry    │
│  TaskRouter   │ TaskPlanner    │ SubTaskExecutor  │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────┐
│            Agent Layer                            │
│  GeneralAgent │ ResearchAgent │ CodingAgent      │
│  BrowserAgent │ WritingAgent  │ ... (11 agents)  │
└──────────────────────┬──────────────────────────┘
                       │
┌──────────────────────┴──────────────────────────┐
│         Infrastructure Layer                      │
│  SQLAlchemy (async) │ SQLite / PostgreSQL         │
│  Playwright         │ FastEmbed / pgvector        │
└─────────────────────────────────────────────────┘
```

## Backend Structure

The backend is a FastAPI application (`backend/app/main.py`) organized into domain modules:

| Module | Purpose |
|--------|---------|
| `api/routes/` | 25 API route modules (auth, chat, missions, etc.) |
| `agents/` | 11 specialized agent implementations |
| `intelligence/` | RAG, context building, adaptive routing, knowledge graph |
| `memory/` | Persistent memory with vector search |
| `orchestration/` | Multi-agent task decomposition and execution |
| `workflows/` | DAG-based workflow engine with triggers |
| `skills/` | Skill registry, discovery, and execution |
| `browser/` | Playwright-based browser automation |
| `artifacts/` | PDF, DOCX, XLSX, PPTX generation |
| `scheduler/` | Cron-like task scheduling |
| `mission/` | Long-running autonomous missions |
| `security/` | Sandbox policies, prompt defense, audit |
| `production/` | Worker pool, metrics, health, backpressure |

## Data Flow

1. **User Request** → FastAPI middleware (rate limiting, backpressure, request ID)
2. **Auth Middleware** → JWT/API key validation
3. **Route Handler** → Delegates to appropriate service
4. **Service Layer** → Orchestrates agents, memory, tools
5. **Agent Execution** → LLM calls, tool invocation, result synthesis
6. **Response** → SSE streaming or JSON response

## Database

- **SQLite** (dev): `nova.db` with aiosqlite async driver
- **PostgreSQL** (prod): asyncpg driver with pgvector extension for vector search
- **Models**: 40+ SQLAlchemy models covering conversations, messages, memory, documents, workflows, missions, schedules, artifacts, and audit logs

## Key Design Decisions

- **Async everywhere**: All database operations and I/O use `async/await`
- **Singleton services**: `MissionService`, `SchedulerEngine`, `BrowserService` use singleton pattern
- **Event-driven**: Orchestrator and workflows emit events for SSE streaming
- **Defense in depth**: Security layers at gateway, sandbox, and prompt levels
