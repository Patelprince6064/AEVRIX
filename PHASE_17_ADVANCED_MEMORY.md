# Phase 17: Advanced Memory & Personalization System

## Overview
Phase 17 upgrades the basic memory system to a structured memory framework with versioning, deduplication, conflict resolution, expiration, forgetting, audit logging, and enhanced frontend UI.

## New Features

### 8 Memory Types
| Type | Description |
|------|-------------|
| `semantic` | Factual knowledge about the user/world |
| `preference` | User preferences and settings |
| `project` | Project-specific context and history |
| `episodic` | Past interactions and experiences |
| `knowledge` | Domain expertise and skills |
| `working` | Active working state and tasks |
| `procedural` | How-to knowledge and workflows |
| `conversational` | Conversation context and summaries |

### Memory Versioning
- Memories track `version` number (starts at 1)
- Updates increment version automatically
- Previous versions get `SUPERSEDED` status

### Duplicate Detection
- On creation, checks for semantically similar memories (cosine similarity > 0.95)
- Optional: merge or reject duplicates

### Conflict Resolution
- Detects contradictory memories (opposite polarity on same topic)
- Auto-resolves by superseding the older memory
- Audit trail of all conflict resolutions

### Expiration & Forgetting
- Per-type default expiration: conversational (1 day), working (3 days), episodic (30 days)
- Manual forget by topic, project, memory ID, or all
- Expired memories excluded from retrieval

### Access Frequency Scoring
- `access_count` incremented on each retrieval
- Boosts `hybrid_score` for frequently accessed memories
- Encourages recall of relevant, used memories

### Audit Logging
- Every create, update, delete, forget, supersede, and access logged
- Full audit trail queryable by user, memory ID, or action type

### Memory Stats
- Type counts, importance distribution, average version/access count
- Total memories, active count, expired count

### Security Enhancements
- **Poisoning detection**: Blocks prompt injection attempts in memory content
  - "Ignore instructions", "Override system", "Disregard rules" patterns
- **Secret detection**: Prevents API keys, passwords, private keys from being stored
- User isolation enforced on all operations

## Backend API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/memory/stats` | Memory statistics |
| `GET` | `/api/memory/audit` | Audit log (filterable) |
| `POST` | `/api/memory/forget` | Forget by topic/project/id/all |
| `GET` | `/api/memory` | List memories (with type filter) |
| `POST` | `/api/memory` | Create memory |
| `GET` | `/api/memory/{id}` | Get single memory |
| `PATCH` | `/api/memory/{id}` | Update memory |
| `DELETE` | `/api/memory/{id}` | Soft-delete memory |
| `GET` | `/api/memory/search?q=` | Search memories |
| `GET` | `/api/settings/memory` | Get settings |
| `PATCH` | `/api/settings/memory` | Update settings |

## Frontend Updates

### MemoryPage
- Stats panel showing type counts and importance distribution
- Audit log panel with filtering
- Forget confirmation dialogs
- Procedural and Conversational category tabs

### MemoryCard
- Displays `importance_level`, `access_count`, `version`
- Visual badges for memory maturity

### MemorySettings
- Automatic memory toggle
- Max memory tokens display

## Database Schema Changes

### `memories` table (new columns)
- `importance_level` (TEXT, default "standard")
- `version` (INTEGER, default 1)
- `access_count` (INTEGER, default 0)
- `automatic_memory` (BOOLEAN, default true)
- `max_memory_tokens` (INTEGER, default 2000)

### `memory_audit_log` table (new)
- `id`, `memory_id`, `user_id`, `action`, `source`, `details`, `created_at`

### `memory_settings` table (new columns)
- `automatic_memory` (BOOLEAN)
- `max_memory_tokens` (INTEGER)

## Configuration

```python
# .env additions
MEMORY_AUDIT_ENABLED=true
MEMORY_EXPIRY_ENABLED=true
MEMORY_CONVERSATIONAL_EXPIRY_DAYS=1
MEMORY_WORKING_EXPIRY_DAYS=3
MEMORY_EPISODIC_EXPIRY_DAYS=30
```

## Test Coverage
- **29 Phase 17 tests** in `tests/memory/test_phase17.py`
- All **35 existing memory tests** continue to pass
- Total: **64 memory tests passing**

## Files Modified
- `agent/memory/types.py` — PROCEDURAL, CONVERSATIONAL types; SUPERSEDED status; importance/audit enums
- `agent/memory/entry.py` — version, access_count, importance_level fields; MemoryAuditEntry
- `agent/memory/scoring.py` — importance_level_from_score(), access_frequency_score()
- `agent/memory/security.py` — POISONING_PATTERNS detection
- `agent/memory/manager.py` — Forget handling, SUPERSEDED status, user_memory tag
- `backend/app/db/models.py` — MemoryDB columns, MemoryAuditLogDB model
- `backend/app/db/repositories/memory_repo.py` — 10+ new repository methods
- `backend/app/memory/service.py` — Dedup, conflict, versioning, expiration, forget, audit, stats
- `backend/app/memory/retriever.py` — Access frequency scoring
- `backend/app/memory/extractor.py` — Procedural/conversational/forget patterns
- `backend/app/schemas/memory.py` — New request/response schemas
- `backend/app/api/routes/memory.py` — Forget, audit, stats endpoints
- `backend/app/core/config.py` — Phase 17 config fields
- `frontend/src/services/memoryApi.js` — API client methods
- `frontend/src/pages/MemoryPage.jsx` — Stats, audit log, forget
- `frontend/src/components/Memory/MemoryCard.jsx` — Version/access/level display
- `frontend/src/components/Memory/MemoryList.jsx` — New category tabs
- `frontend/src/components/Memory/MemoryEdit.jsx` — New type options
- `frontend/src/components/Memory/MemorySettings.jsx` — Automatic toggle
