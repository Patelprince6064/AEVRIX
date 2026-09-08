# PHASE 20 — Scheduler & Automation Engine

## Architecture

```
USER
  ↓
AEVRIX AGENT
  ↓
NATURAL LANGUAGE INPUT
  ↓
SCHEDULE PARSER (parser.py)
  ↓
STRUCTURED SCHEDULE CONFIG
  ↓
SCHEDULER ENGINE (engine.py)
  ↓
TASK QUEUE / POLLING LOOP
  ↓
DISTRIBUTED LOCK
  ↓
TASK EXECUTOR (executor.py)
  ↓
AGENT / WORKFLOW / SKILL / TOOLS
  ↓
VERIFICATION
  ↓
RESULT → NOTIFICATION / ARTIFACT / CHAT
```

## Components

### 1. Database Models (`db/models.py`)

| Model | Table | Purpose |
|-------|-------|---------|
| `ScheduledTaskDB` | `scheduled_tasks` | Scheduled task definitions |
| `ScheduledTaskExecutionDB` | `scheduled_task_executions` | Execution history records |

### 2. Schedule Parser (`scheduler/parser.py`)

Converts natural language to structured schedule configs:

| Input | Parsed As |
|-------|-----------|
| "Every day at 8 AM" | recurring/daily/08:00 |
| "Every Monday at 9 AM" | recurring/weekly/monday/09:00 |
| "Every first day of the month" | recurring/monthly/1/09:00 |
| "Every 2 hours" | interval/7200s |
| "In 30 minutes" | delay/1800s |
| "Tomorrow at 8 PM" | one_time/20:00/tomorrow |
| "Every weekday at 8 AM" | recurring/weekly/mon-fri/08:00 |
| "Every morning" | recurring/daily/08:00 |
| "Every evening" | recurring/daily/18:00 |

### 3. Scheduler Engine (`scheduler/engine.py`)

Core service providing:
- `create_task()` — Create scheduled tasks
- `get_task()` / `list_tasks()` — Retrieve tasks
- `update_task()` — Modify task properties
- `pause_task()` / `resume_task()` — Control execution
- `cancel_task()` / `delete_task()` — Remove tasks
- `run_now()` — Manual trigger
- `get_executions()` — Execution history
- `get_health()` — System health

**Polling Loop**: Runs every `SCHEDULER_POLL_INTERVAL` seconds (default 30s), finds due tasks, acquires locks, and executes them.

**Distributed Locking**: Each task execution acquires a database-level lock (`lock_key` + `lock_until`) to prevent duplicate execution across workers.

### 4. Task Executor (`scheduler/executor.py`)

Routes scheduled tasks to existing AEVRIX infrastructure:
- **Workflow**: `workflow_id` → `WorkflowEngine.run_workflow_now()`
- **Skill**: `skill_id` → `SkillExecutor.execute_skill()`
- **Agent**: Default → `Orchestrator.run()` or `AgentRegistry.find_best_agent()`

### 5. API Routes (`api/routes/scheduler.py`)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/scheduled-tasks/` | POST | Create task |
| `/api/scheduled-tasks/` | GET | List tasks |
| `/api/scheduled-tasks/parse` | POST | Parse natural language |
| `/api/scheduled-tasks/health` | GET | Scheduler health |
| `/api/scheduled-tasks/{id}` | GET | Get task |
| `/api/scheduled-tasks/{id}` | PATCH | Update task |
| `/api/scheduled-tasks/{id}` | DELETE | Delete task |
| `/api/scheduled-tasks/{id}/pause` | POST | Pause task |
| `/api/scheduled-tasks/{id}/resume` | POST | Resume task |
| `/api/scheduled-tasks/{id}/cancel` | POST | Cancel task |
| `/api/scheduled-tasks/{id}/run-now` | POST | Manual trigger |
| `/api/scheduled-tasks/{id}/executions` | GET | Execution history |

### 6. Frontend (`pages/AutomationsPage.jsx`)

Full automations dashboard with:
- Task list with status indicators
- Natural language and form-based creation
- Pause/Resume/Cancel/Run Now controls
- Edit modal for task properties
- Execution history modal
- Filter by status
- Dark theme matching AEVRIX identity

## Task Types

| Type | Description | Example |
|------|-------------|---------|
| `one_time` | Runs once at specified time | "Tomorrow at 8 PM remind me to study" |
| `recurring` | Runs on repeating schedule | "Every day at 8 AM give me AI news" |
| `interval` | Runs every N seconds | "Check deployment every hour" |
| `delay` | Runs after specified delay | "Remind me in 30 minutes" |
| `condition_watch` | Runs until condition met | "Check deployment hourly, notify if fails" |

## Task Status

| Status | Description |
|--------|-------------|
| `active` | Task is enabled and scheduled |
| `paused` | Task is temporarily disabled |
| `running` | Task is currently executing |
| `completed` | One-time task finished successfully |
| `failed` | Task failed after max retries |
| `cancelled` | User cancelled the task |
| `expired` | Task reached expiration |
| `waiting_approval` | Awaiting approval for sensitive action |

## Timezone Support

All schedules are timezone-aware using Python `zoneinfo`:
- Store timezone as IANA string (e.g., `Asia/Kolkata`)
- Compute next run in local timezone, convert to UTC for storage
- DST handled automatically by `zoneinfo` library
- No manual DST calculations

## Security Controls

1. **User Isolation**: Every task scoped to `user_id`
2. **Authorization**: All operations verify JWT + ownership
3. **Input Validation**: Schedule configs validated before storage
4. **Resource Limits**: `MAX_SCHEDULED_TASKS_PER_USER` (50)
5. **Execution Limits**: `max_runs`, `max_retries`, `timeout_seconds`
6. **Concurrency Limits**: `SCHEDULER_MAX_CONCURRENT_EXECUTIONS` (5)
7. **Distributed Locking**: Prevents duplicate execution
8. **Approval Integration**: Sensitive actions require approval
9. **Prompt Injection Protection**: Task prompts treated as untrusted

## Configuration

```python
# Phase 20 settings in config.py
SCHEDULER_ENABLED = True
SCHEDULER_POLL_INTERVAL = 30.0
MAX_SCHEDULED_TASKS_PER_USER = 50
MAX_SCHEDULED_TASK_EXECUTIONS = 200
SCHEDULER_MAX_CONCURRENT_EXECUTIONS = 5
SCHEDULER_TASK_TIMEOUT = 300.0
SCHEDULER_RETRY_DELAY = 60.0
SCHEDULER_APPROVAL_EXPIRY = 3600.0
```

## Integration Points

| System | Integration |
|--------|-------------|
| Agent | Tasks executed via Orchestrator or direct agent |
| Workflows | Tasks can trigger existing workflows |
| Skills | Tasks can invoke existing skills |
| Memory | Tasks may read memory when relevant |
| RAG | Tasks may use RAG for document queries |
| Browser | Tasks may use browser agent (with security) |
| Artifacts | Tasks may generate PDF/DOCX/XLSX/PPTX |
| Notifications | Completion/failure notifications sent |
| SSE | Real-time event streaming for task lifecycle |

## Files Created

| File | Purpose |
|------|---------|
| `backend/app/scheduler/__init__.py` | Module init |
| `backend/app/scheduler/models.py` | Pydantic schemas |
| `backend/app/scheduler/parser.py` | NL schedule parser |
| `backend/app/scheduler/executor.py` | Task executor |
| `backend/app/scheduler/engine.py` | Core scheduler engine |
| `backend/app/api/routes/scheduler.py` | API endpoints |
| `frontend/src/pages/AutomationsPage.jsx` | Frontend UI |
| `tests/test_phase20.py` | Test suite |

## Files Modified

| File | Changes |
|------|---------|
| `backend/app/db/models.py` | Added ScheduledTaskDB, ScheduledTaskExecutionDB |
| `backend/app/core/config.py` | Added Phase 20 config settings |
| `backend/app/api/routes/__init__.py` | Registered scheduler router |
| `backend/app/main.py` | Added scheduler startup/shutdown |
| `frontend/src/services/api.js` | Added scheduler API functions |
| `frontend/src/App.jsx` | Added automations page navigation |
