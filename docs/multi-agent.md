# Multi-Agent Orchestration

## Overview

AEVRIX's orchestrator decomposes complex user goals into subtasks, assigns them to specialized agents, manages dependencies, executes them in parallel where possible, and synthesizes results.

## Implementation

- `backend/app/orchestration/orchestrator.py` — Central `Orchestrator` class
- `backend/app/orchestration/task_router.py` — Routes tasks to agents by capability
- `backend/app/orchestration/task_planner.py` — Decomposes goals into task graphs
- `backend/app/orchestration/task_graph.py` — DAG data structure for task dependencies
- `backend/app/orchestration/scheduler.py` — Manages concurrent task execution
- `backend/app/orchestration/executor.py` — `SubTaskExecutor` runs individual agents
- `backend/app/orchestration/context_manager.py` — Manages shared context between agents
- `backend/app/orchestration/aggregator.py` — Combines multi-agent results
- `backend/app/orchestration/approval_manager.py` — Human-in-the-loop approval
- `backend/app/orchestration/cancellation.py` — Cooperative cancellation

## Execution Flow

```
PLAN → DELEGATE → ACT → OBSERVE → VERIFY → SYNTHESIZE
```

1. **PLAN**: `TaskRouter` determines if multi-agent is needed. `TaskPlanner` creates a `TaskGraph` with nodes (subtasks) and edges (dependencies).
2. **DELEGATE**: `TaskScheduler` identifies ready tasks (all dependencies satisfied).
3. **ACT**: `SubTaskExecutor` runs agents with timeouts. Independent tasks run in parallel.
4. **OBSERVE**: Results are collected. Failed tasks retry with backoff.
5. **VERIFY**: Optional verification agent checks quality of all results.
6. **SYNTHESIZE**: `ResultAggregator` merges results and detects conflicts.

## Loop Prevention

- Max orchestration steps: 12 (configurable)
- Max LLM calls per orchestration: 20
- Visited-state tracking prevents duplicate agent execution
- Per-agent call limits

## Security Controls

- Agent outputs are sanitized against prompt injection before use as context
- Tool permissions enforced per-agent (least-privilege)
- All data scoped by `user_id` (user isolation)

## Event Streaming

The orchestrator emits events via `OrchestratorEvent` for real-time SSE:
- `orchestration_started`, `planning_completed`, `task_started`, `task_completed`, `task_failed`, `verification_completed`, `orchestration_completed`
