# PHASE 21: Long-Running Autonomous Agent Engine

## Architecture

Phase 21 adds a persistent, stateful mission engine that allows AEVRIX to receive high-level objectives and autonomously work through multiple steps over extended periods.

### Core Components

```
Mission Service (Service Layer)
├── MissionPlanner     → Converts objectives into structured task plans
├── TaskExecutor       → Executes individual tasks with verification
├── CheckpointManager  → Saves/restores mission state for recovery
├── RecoveryManager    → Handles crash recovery, heartbeats, timeouts
└── MissionEventBus    → SSE event streaming for real-time progress
```

### Database Models

| Model | Purpose |
|-------|---------|
| `MissionDB` | Persistent mission record with status, plan, limits |
| `MissionTaskDB` | Individual tasks within a mission plan |
| `MissionExecutionDB` | Execution attempt records per task |
| `MissionCheckpointDB` | Checkpoint snapshots for crash recovery |
| `MissionEventDB` | Event log for timeline and observability |

### Mission Status Flow

```
DRAFT → PLANNING → READY → RUNNING → COMPLETED
                                  ↓
                              WAITING
                                  ↓
                              RUNNING
                                  ↓
                            REPLANNING → RUNNING
                                  ↓
                              PAUSED → RUNNING
                                  ↓
                            WAITING_FOR_APPROVAL → RUNNING
                                  ↓
                            FAILED / CANCELLED / TIMED_OUT / EXPIRED
```

### Task Status Flow

```
PENDING → READY → RUNNING → COMPLETED
                    ↓
                  WAITING → RUNNING
                    ↓
            WAITING_FOR_APPROVAL → RUNNING
                    ↓
                  FAILED → READY (retry)
                    ↓
                SKIPPED / BLOCKED / CANCELLED
```

## Key Features

### 1. Persistent State
All mission state is stored in the database. Server restarts do not lose mission progress.

### 2. Checkpointing
After every meaningful execution, a checkpoint is saved containing:
- Mission state and current step
- Completed and pending tasks
- Task results and observations
- Plan version and metadata

### 3. Crash Recovery
On restart, the recovery system:
- Detects missions with stale leases
- Reconciles running tasks
- Resumes from last checkpoint

### 4. Heartbeat Monitoring
Workers update `last_heartbeat` every 15 seconds. If no heartbeat is received within `MISSION_HEARTBEAT_TIMEOUT`, the worker is marked stale and the mission is recovered.

### 5. Adaptive Replanning
When a task fails and retries are exhausted, the system:
1. Analyzes the failure
2. Creates alternative tasks
3. Updates the plan version
4. Continues execution

### 6. Resource Limits
Enforced limits prevent runaway missions:
- `MISSION_MAX_RUNTIME` (default: 3600s)
- `MISSION_MAX_STEPS` (default: 50)
- `MISSION_MAX_TOOL_CALLS` (default: 200)
- `MISSION_MAX_MODEL_CALLS` (default: 100)
- `MISSION_MAX_REPLANS` (default: 5)
- `MAX_ACTIVE_MISSIONS_PER_USER` (default: 5)
- `MAX_GLOBAL_ACTIVE_MISSIONS` (default: 20)

### 7. Human-in-the-Loop
The existing approval system remains authoritative. Sensitive actions require user approval.

### 8. Verification
Every task can have verification criteria. Tasks are only marked completed after verification passes.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/missions/` | Create a new mission |
| GET | `/api/missions/` | List missions |
| GET | `/api/missions/stats` | Get mission statistics |
| GET | `/api/missions/{id}` | Get mission details |
| PATCH | `/api/missions/{id}` | Update mission |
| POST | `/api/missions/{id}/plan` | Create plan |
| POST | `/api/missions/{id}/run` | Start execution |
| POST | `/api/missions/{id}/pause` | Pause mission |
| POST | `/api/missions/{id}/resume` | Resume mission |
| POST | `/api/missions/{id}/cancel` | Cancel mission |
| GET | `/api/missions/{id}/tasks` | Get mission tasks |
| GET | `/api/missions/{id}/executions` | Get execution history |
| GET | `/api/missions/{id}/events` | Get event timeline |
| GET | `/api/missions/{id}/checkpoints` | Get checkpoints |
| GET | `/api/missions/stream/{id}` | SSE event stream |
| POST | `/api/missions/preview-plan` | Preview plan without creating |

## SSE Events

| Event | Description |
|-------|-------------|
| `mission_created` | Mission created |
| `mission_planning` | Planning started |
| `mission_ready` | Plan created, ready to run |
| `mission_started` | Execution started |
| `mission_task_started` | Task execution started |
| `mission_task_completed` | Task completed successfully |
| `mission_task_failed` | Task execution failed |
| `mission_replanning` | Replan triggered |
| `mission_waiting` | Waiting for dependency |
| `mission_waiting_approval` | Waiting for user approval |
| `mission_checkpoint` | Checkpoint saved |
| `mission_paused` | Mission paused |
| `mission_resumed` | Mission resumed |
| `mission_completed` | Mission completed |
| `mission_failed` | Mission failed |
| `mission_cancelled` | Mission cancelled |
| `mission_timed_out` | Mission timed out |
| `mission_error` | Unexpected error |

## Frontend

### Components
- `MissionsPage.jsx` - Mission dashboard with list, create, detail views
- `missionApi.js` - API client for mission operations

### Navigation
Missions accessible via sidebar button (clipboard icon) in the agent interface.

## Integration Points

### Existing Systems Reused
- **Agents**: Research, coding, data, writing, document, verification, browser, general agents
- **Workflows**: Can be invoked as mission tasks
- **Skills**: Can be assigned to mission tasks
- **Memory**: Mission context uses existing memory system
- **RAG**: Document retrieval for research missions
- **Browser**: Web research automation
- **Python**: Data analysis and code execution
- **Artifacts**: PDF/DOCX/XLSX/PPTX generation
- **Scheduler**: Can trigger missions via scheduled tasks
- **Approval System**: Sensitive actions require approval
- **SSE**: Event streaming via existing infrastructure
- **Notifications**: Mission completion/failure notifications

## Configuration

All settings in `backend/app/core/config.py`:

```python
MISSIONS_ENABLED = True
MAX_ACTIVE_MISSIONS_PER_USER = 5
MAX_GLOBAL_ACTIVE_MISSIONS = 20
MISSION_MAX_RUNTIME = 3600.0
MISSION_MAX_STEPS = 50
MISSION_MAX_TOOL_CALLS = 200
MISSION_MAX_MODEL_CALLS = 100
MISSION_MAX_SUBAGENTS = 10
MISSION_MAX_RETRIES = 3
MISSION_RETRY_BACKOFF_BASE = 2.0
MISSION_HEARTBEAT_TIMEOUT = 120.0
MISSION_CHECKPOINT_INTERVAL = 10.0
MISSION_APPROVAL_TIMEOUT = 3600.0
MISSION_PLANNING_TIMEOUT = 120.0
MISSION_VERIFICATION_ENABLED = True
MISSION_REPLANNING_ENABLED = True
MISSION_MAX_REPLANS = 5
MISSION_DATA_RETENTION_DAYS = 90
```

## Security

- All missions are scoped to authenticated users
- User isolation enforced via `WHERE user_id = authenticated_user`
- External content treated as untrusted data
- Approval system remains authoritative for sensitive actions
- Resource limits prevent abuse
- No bypass of existing security boundaries

## Files Created

```
backend/app/mission/__init__.py
backend/app/mission/models.py
backend/app/mission/service.py
backend/app/mission/planner.py
backend/app/mission/executor.py
backend/app/mission/checkpoint.py
backend/app/mission/recovery.py
backend/app/mission/events.py
backend/app/schemas/mission.py
backend/app/api/routes/mission.py
frontend/src/services/missionApi.js
frontend/src/components/Missions/MissionsPage.jsx
tests/test_phase21.py
docs/PHASE_21_AUTONOMOUS_AGENT.md
docs/PHASE_21_TEST_REPORT.md
```

## Files Modified

```
backend/app/core/config.py          (Phase 21 settings added)
backend/app/db/models.py            (5 new mission tables)
backend/app/api/routes/__init__.py  (mission router registered)
backend/app/main.py                 (mission engine startup)
frontend/src/App.jsx                (missions page navigation)
```
