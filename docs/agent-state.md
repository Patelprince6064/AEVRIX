# NOVA Agent — Agent State Management (Phase 3)

## 1. Overview

`AgentState` (`agent/core/state.py`) represents the runtime execution context, plan status, observation history, and safety limits of an active task.

---

## 2. State Model

```python
@dataclass
class AgentState:
    task_id: str
    conversation_id: str
    user_goal: str
    current_plan: Optional[Plan]
    current_step: int
    completed_steps: List[Dict[str, Any]]
    pending_steps: List[Dict[str, Any]]
    observations: List[Observation]
    tool_results: List[Dict[str, Any]]
    errors: List[Dict[str, Any]]
    status: TaskStatus
    iteration: int
    max_iterations: int
    consecutive_retries: int
    last_action: Optional[Action]
    started_at: datetime
    updated_at: datetime
    metadata: Dict[str, Any]
```

---

## 3. Database Persistence

Each active task and its execution artifacts are persisted asynchronously:

- `agent_tasks` (`AgentTaskDB`): Task metadata, conversation foreign key, serialized JSON plan, execution status, wall duration.
- `agent_steps` (`AgentStepDB`): Step descriptions, associated tools, start/completion timestamps, and status.
- `agent_observations` (`AgentObservationDB`): Tool execution outputs, error messages, and step associations.
