# PHASE 15 — WORKFLOW ENGINE & WORKFLOW ORCHESTRATION

## Architecture

```
User Request
    |
    v
Workflow Engine
    |
    v
Workflow Validator + DAG Validator
    |
    v
Execution Manager (DAG-based)
    |
    +--> Parallel Step Group 1
    |      |
    |      +--> Agent Step (calls existing orchestrator)
    |      +--> Tool Step (calls existing tools)
    |      +--> Transform Step (data transformation)
    |
    +--> Parallel Step Group 2
    |      |
    |      +--> Verify Step (calls verification agent)
    |      +--> Output Step (format results)
    |
    v
Checkpoint Manager
    |
    v
Result Synthesis
```

## Components

### 1. Workflow Definition (`definition.py`)

**WorkflowStatus** — 12 states:
`draft`, `validating`, `ready`, `active`, `paused`, `running`, `queued`, `waiting`, `waiting_approval`, `completed`, `failed`, `cancelled`, `disabled`

**StepType** — 8 types:
- `AGENT` — Dispatches to existing Phase 14 agents via orchestrator
- `TOOL` — Calls existing AEVRIX tools
- `TRANSFORM` — Safe data transformation (select, filter, merge, format)
- `CONDITION` — Controlled conditional branching
- `PARALLEL` — Group of independent steps
- `VERIFY` — Uses existing verification agent
- `OUTPUT` — Formats and stores final output
- `WAIT` — Controlled delay

**StepStatus** — 10 states:
`pending`, `ready`, `running`, `retrying`, `completed`, `failed`, `skipped`, `timed_out`, `cancelled`, `paused`

**FailurePolicy** — 5 policies:
- `STOP` — Stop workflow on failure
- `RETRY` — Retry according to retry policy
- `CONTINUE` — Continue with remaining steps
- `SKIP` — Skip failed step
- `REPLAN` — Replan with orchestrator

**WorkflowStep** — Enhanced with:
- `step_type` — Type of step
- `dependencies` — List of prerequisite step IDs
- `input_mapping` — Safe template-based input resolution
- `output_mapping` — Safe template-based output mapping
- `retry_policy` — Per-step retry configuration
- `failure_policy` — Per-step failure handling
- `condition` — Conditional execution expression

**RetryPolicy** — Per-step retry configuration:
- `max_retries` — Maximum retry attempts
- `retry_delay` — Base delay between retries
- `backoff_multiplier` — Exponential backoff multiplier
- `retryable_errors` — Patterns that trigger retries

### 2. DAG Validator (`dag.py`)

Validates workflow DAG structure:
- **Cycle detection** — DFS-based with recursion stack
- **Missing dependencies** — References to non-existent steps
- **Self-dependency** — Steps depending on themselves
- **Depth limit** — Prevents excessively deep dependency chains
- **Duplicate IDs** — Ensures unique step identifiers

### 3. DAG Executor (`dag.py`)

Manages execution order and parallel groups:
- `initialize()` — Builds dependency graph
- `get_ready_steps()` — Returns steps with no unmet dependencies
- `mark_completed()` — Updates graph, returns newly ready steps
- `mark_failed()` — Blocks dependent steps
- `is_complete()` — Checks if all steps finished
- `get_execution_levels()` — Returns topological sort levels

### 4. Execution Manager (`execution.py`)

DAG-based workflow execution:
- **Parallel execution** — Independent steps run concurrently
- **Input mapping** — Safe `{{variable}}` resolution
- **Output mapping** — Structured output extraction
- **Condition evaluation** — Safe boolean expression evaluation
- **Retry with backoff** — Per-step configurable retries
- **Timeout enforcement** — Per-step and per-workflow timeouts
- **Checkpointing** — State persistence after each step
- **Event emission** — Real-time execution events

### 5. Template Resolution

Safe variable resolution:
- `{{input.topic}}` — User-provided input
- `{{step.research.result}}` — Step output references
- `{{workflow.execution_id}}` — Workflow metadata
- `{{execution.user_id}}` — Execution context

**Security**: Only whitelisted prefixes allowed. No arbitrary code execution.

### 6. Workflow Templates (`templates.py`)

Four pre-built templates:

1. **AI Research Workflow** — Research → Analyze → Verify → Report
2. **Code Development Workflow** — Plan → Generate → Execute → Verify
3. **Document Analysis Workflow** — Retrieve → Analyze → Verify → Respond
4. **Multi-Agent Workflow** — Research + Documents → Combine → Code → Test → Verify → Output

### 7. API Routes (`workflows.py`)

23 endpoints with authentication and user isolation:

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/workflows/` | Create workflow |
| GET | `/api/workflows/` | List user workflows |
| GET | `/api/workflows/templates` | List templates |
| POST | `/api/workflows/templates/{id}` | Create from template |
| GET | `/api/workflows/{id}` | Get workflow detail |
| PATCH | `/api/workflows/{id}` | Update workflow |
| DELETE | `/api/workflows/{id}` | Delete workflow |
| POST | `/api/workflows/{id}/activate` | Activate |
| POST | `/api/workflows/{id}/pause` | Pause |
| POST | `/api/workflows/{id}/resume` | Resume |
| POST | `/api/workflows/{id}/cancel` | Cancel |
| POST | `/api/workflows/{id}/run` | Execute now |
| GET | `/api/workflows/{id}/executions` | List executions |
| GET | `/api/workflows/{id}/executions/{eid}` | Execution detail |
| POST | `/api/workflows/{id}/executions/{eid}/pause` | Pause execution |
| POST | `/api/workflows/{id}/executions/{eid}/resume` | Resume execution |
| POST | `/api/workflows/{id}/executions/{eid}/cancel` | Cancel execution |
| GET | `/api/workflows/{id}/executions/{eid}/stream` | SSE stream |
| POST | `/api/workflows/{id}/test` | Dry run test |
| POST | `/api/workflows/{id}/duplicate` | Duplicate workflow |
| POST | `/api/workflows/{id}/validate` | Validate workflow |
| GET | `/api/workflows/upcoming` | Upcoming scheduled runs |
| GET | `/api/workflows/status` | Scheduler health |

### 8. Frontend Components

- **WorkflowList** — Workflow list with status tabs, template browser
- **WorkflowBuilder** — Create/edit with step configuration, dependencies, retry settings
- **WorkflowCard** — Status display, action buttons, execution history
- **ExecutionDetails** — Step-by-step results with status, duration, output

### 9. SSE Streaming Events

Events emitted during execution:
- `workflow_started`
- `workflow_step_started`
- `workflow_step_completed`
- `workflow_step_failed`
- `workflow_step_retrying`
- `workflow_completed`
- `workflow_failed`
- `workflow_cancelled`
- `heartbeat`

## Security Controls

- **User isolation** — Every endpoint checks workflow ownership
- **Authentication** — JWT Bearer required on all endpoints
- **Input validation** — Template variables limited to whitelisted prefixes
- **Prompt injection** — Agent outputs sanitized before use
- **Resource limits** — Max steps (20), max retries, timeouts enforced
- **Permission model** — Allowed/denied tools per workflow

## Test Results

**266 tests passing** across:
- `test_phase15.py` — 83 tests (new Phase 15 tests)
- `test_workflow_engine.py` — 23 tests (engine CRUD & transitions)
- `test_workflow_definition.py` — 17 tests (definition model)
- `test_workflow_validator.py` — 19 tests (validation logic)
- `test_execution_manager.py` — 19 tests (execution & checkpoints)
- `test_end_to_end.py` — 16 tests (full lifecycle)
- `test_trigger_engine.py` — 18 tests (schedule triggers)
- `test_condition_engine.py` — 29 tests (condition evaluation)
- `test_recovery.py` — 19 tests (recovery logic)
- `test_notification_service.py` — 16 tests (notifications)

## Files Modified

- `backend/app/workflows/definition.py` — Enhanced with DAG, step types, dependencies
- `backend/app/workflows/engine.py` — DAG execution, SSE streaming, validation
- `backend/app/workflows/execution.py` — DAG-based execution manager
- `backend/app/workflows/state.py` — Returns WorkflowDefinition objects
- `backend/app/workflows/validator.py` — Compatible with engine calls
- `backend/app/api/routes/workflows.py` — Auth, user isolation, new endpoints
- `frontend/src/components/Workflows/WorkflowList.jsx` — Templates, new API format
- `frontend/src/components/Workflows/WorkflowBuilder.jsx` — Step types, dependencies
- `frontend/src/components/Workflows/WorkflowCard.jsx` — Enhanced display
- `frontend/src/components/Workflows/ExecutionDetails.jsx` — Step results view

## Files Created

- `backend/app/workflows/dag.py` — DAG validator and executor
- `backend/app/workflows/templates.py` — Workflow templates
- `tests/workflows/test_phase15.py` — 83 comprehensive tests

## Known Limitations

- Checkpointing is in-memory only (not persisted to database)
- REPLAN failure policy requires integration with orchestrator planner
- PARALLEL step type is a container (parallelism handled at DAG level)
- No graphical node editor (text-based builder only)
- No database-backed workflow persistence (in-memory state manager)
