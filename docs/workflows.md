# Workflow Engine

## Overview

AEVRIX includes a DAG-based workflow engine for creating automated, multi-step processes with triggers, conditions, and recovery.

## Implementation

- `backend/app/workflows/engine.py` — `WorkflowEngine` central controller
- `backend/app/workflows/definition.py` — Workflow data model and status transitions
- `backend/app/workflows/dag.py` — `DAGValidator` for dependency validation
- `backend/app/workflows/execution.py` — `WorkflowExecutionManager` runs workflows
- `backend/app/workflows/triggers.py` — `TriggerEngine` for schedule/condition triggers
- `backend/app/workflows/conditions.py` — `ConditionEngine` for condition evaluation
- `backend/app/workflows/state.py` — `WorkflowStateManager` persistence
- `backend/app/workflows/recovery.py` — `RecoveryManager` for failed executions
- `backend/app/workflows/validator.py` — `WorkflowValidator` definition validation

## Workflow Lifecycle

```
Draft → Active → Running → Completed/Failed
                ↕ Paused
```

Status transitions are enforced by `WORKFLOW_TRANSITIONS`.

## Trigger Types

| Type | Description |
|------|-------------|
| `manual` | User-triggered via API |
| `schedule` | Cron-like schedule (hourly, daily, weekly, monthly) |
| `condition` | Data-driven conditions (equals, greater_than, contains, etc.) |
| `event` | Event-based triggers |

## Execution

1. Workflow is validated (DAG structure, step definitions)
2. Steps are topologically sorted into execution layers
3. Independent steps within a layer run in parallel
4. Each step invokes an agent with configured parameters
5. Step results feed into downstream steps
6. Checkpoints are saved for recovery
7. Failed steps retry with configurable backoff

## Key Features

- **Versioned definitions**: Each update creates a new version
- **DAG validation**: Circular dependencies detected and rejected
- **Audit logging**: Every workflow action is logged
- **Notifications**: Configurable notifications on completion/failure
- **Missed schedule handling**: skip, catch_up, or run_once policies
- **Background polling**: Scheduler checks for due workflows every 30 seconds

## Configuration

- `MAX_ACTIVE_WORKFLOWS`: 50
- `MAX_WORKFLOW_STEPS`: 20
- `MAX_CONCURRENT_WORKFLOWS`: 5
- `WORKFLOW_HEARTBEAT_TIMEOUT`: 120s
- `MISSED_SCHEDULE_POLICY`: "skip"
