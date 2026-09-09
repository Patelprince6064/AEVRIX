# Scheduler System

## Overview

AEVRIX includes a cron-like scheduler for automating recurring tasks: agent prompts, workflow triggers, and skill execution.

## Implementation

- `backend/app/scheduler/engine.py` — `SchedulerEngine` singleton with polling loop
- `backend/app/scheduler/parser.py` — `ScheduleParser` for cron/schedule parsing
- `backend/app/scheduler/executor.py` — `ScheduledTaskExecutor` runs task payloads
- `backend/app/scheduler/models.py` — Schedule configuration data models

## Schedule Types

| Type | Description |
|------|-------------|
| `one_time` | Executes once at scheduled time |
| `interval` | Repeats at fixed intervals (minutes/hours/days) |
| `daily` | Runs at specific time each day |
| `weekly` | Runs on specific days of the week |
| `monthly` | Runs on specific day of month |
| `cron` | Full cron expression support |

## Task Execution

1. `SchedulerEngine._tick()` polls for due tasks every 30 seconds
2. Distributed lock acquired to prevent duplicate execution
3. Execution record created in `scheduled_task_executions`
4. Task executor runs the configured prompt/action
5. On success: next run time computed, retry count reset
6. On failure: retry count incremented, task disabled after max retries
7. Events emitted: `scheduled_task_started`, `scheduled_task_completed`, `scheduled_task_failed`

## CRUD Operations

- Create tasks with schedule configuration
- Pause/resume/cancel tasks
- Manual trigger (`run_now`)
- Execution history with pagination
- Health check endpoint

## Safety

- Distributed locking prevents concurrent execution of same task
- Max runs limit prevents infinite execution
- Expiration timestamps for auto-disable
- Timeout enforcement per execution
- User ownership checks on all operations

## Configuration

- `SCHEDULER_POLL_INTERVAL`: 30s
- `MAX_SCHEDULED_TASKS_PER_USER`: 50
- `MAX_SCHEDULED_TASK_EXECUTIONS`: 200
- `SCHEDULER_MAX_CONCURRENT_EXECUTIONS`: 5
- `SCHEDULER_TASK_TIMEOUT`: 300s
- `SCHEDULER_RETRY_DELAY`: 60s
