# API Endpoints

All endpoints are prefixed with `/api`. The API router is defined in `backend/app/api/routes/__init__.py`.

## Route Groups

| Prefix | Module | Description |
|--------|--------|-------------|
| `/api/auth` | `auth.py` | Registration, login, logout, Google OAuth, API keys |
| `/api/chat` | `chat.py` | Send messages, stream responses |
| `/api/conversations` | `conversations.py` | CRUD for conversation sessions |
| `/api/agent` | `agent.py` | Single-agent task execution |
| `/api/orchestration` | `orchestration.py` | Multi-agent orchestration |
| `/api/missions` | `mission.py` | Long-running mission management |
| `/api/memory` | `memory.py` | Memory CRUD, search, settings |
| `/api/files` | `files.py` | File upload, download, processing |
| `/api/documents` | `documents.py` | Document chunking and RAG |
| `/api/skills` | `skills.py` | Skill registry, discovery, execution |
| `/api/workflows` | `workflows.py` | Workflow CRUD, execution, triggers |
| `/api/scheduler` | `scheduler.py` | Scheduled task management |
| `/api/browser` | `browser.py` | Browser session and automation |
| `/api/computer-use` | `computer_use.py` | Computer-use session management |
| `/api/artifacts` | `artifacts.py` | Document/artifact generation |
| `/api/intelligence` | `intelligence.py` | Knowledge graph, project knowledge |
| `/api/evaluation` | `evaluation.py` | Agent task evaluation results |
| `/api/notifications` | `notifications.py` | In-app notification management |
| `/api/projects` | `projects.py` | Project management |
| `/api/admin` | `admin.py` | Admin-only operations |
| `/api/usage` | `usage.py` | Resource usage statistics |
| `/api/production` | `production.py` | Health, metrics, worker status |
| `/api/health` | `health.py` | Health check endpoints |

## Authentication

Most endpoints require authentication via:
- **JWT Bearer token**: `Authorization: Bearer <token>`
- **API key**: `X-API-Key: <key>`

Public endpoints: `/api/auth/login`, `/api/auth/register`, `/api/auth/google`, `/api/health/*`

## Response Format

All responses follow a consistent error structure:
```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description"
  }
}
```

## Streaming

Chat and orchestration endpoints support SSE (Server-Sent Events) for real-time event streaming. Set `Accept: text/event-stream` to receive events.

## Rate Limiting

Applied per-client-IP with different limits per endpoint type:
- Login/Register: 10-60 req/min
- Chat: 60-120 req/min
- Default: 200-500 req/min

Limits are stricter in production.
