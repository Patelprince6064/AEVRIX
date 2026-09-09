# Mission System

## Overview

Missions are long-running autonomous agent tasks that execute multi-step plans with checkpointing, recovery, replanning, and verification.

## Implementation

- `backend/app/mission/service.py` — `MissionService` core engine
- `backend/app/mission/planner.py` — `MissionPlanner` creates execution plans
- `backend/app/mission/executor.py` — `TaskExecutor` runs individual mission tasks
- `backend/app/mission/checkpoint.py` — `CheckpointManager` saves/restores state
- `backend/app/mission/recovery.py` — `RecoveryManager` handles failures and stale workers
- `backend/app/mission/events.py` — Event bus for mission events
- `backend/app/mission/models.py` — Mission status, task status, and transition definitions

## Mission Lifecycle

```
Draft → Planning → Ready → Running → Completed
                        ↕      ↕ Replanning
                      Waiting  Paused
                               ↓
                           Failed / Timed Out / Cancelled
```

## Execution Flow

1. **Create**: User defines objective, priority, resource limits
2. **Plan**: `MissionPlanner` decomposes objective into ordered tasks with dependencies
3. **Run**: `TaskExecutor` runs tasks sequentially (respecting dependencies)
4. **Verify**: Each task result is verified against its verification criteria
5. **Replan**: If a task fails and replanning is enabled, a new plan is created from the current state
6. **Finalize**: Mission completes when all tasks succeed, or fails if critical tasks remain failed

## Resource Limits

| Limit | Default |
|-------|---------|
| Max runtime | 3600s (1 hour) |
| Max steps | 50 |
| Max tool calls | 200 |
| Max model calls | 100 |
| Max retries per task | 3 |
| Max replans | 5 |
| Max active missions per user | 5 |
| Max global active missions | 20 |

## Recovery & Checkpointing

- **Heartbeat loop**: Updates worker heartbeat every 15 seconds
- **Timeout loop**: Checks for timed-out missions every 30 seconds
- **Recovery loop**: Recovers incomplete missions and checks stale workers every 60 seconds
- **Checkpoints**: Saved at configurable intervals for crash recovery
- **Worker leasing**: Distributed lease prevents duplicate execution

## Events

Mission events are emitted for real-time UI updates:
- `mission_created`, `mission_planning`, `mission_ready`, `mission_started`
- `mission_task_started`, `mission_task_completed`, `mission_task_failed`
- `mission_replanning`, `mission_completed`, `mission_failed`, `mission_timed_out`
