# NOVA Agent — Planning & Dynamic Replanning (Phase 3)

## 1. Overview

The **Planner** (`agent/core/planner.py`) determines whether user goals require multi-step decomposition, synthesizes structured plans, and dynamically adapts plans when failures or unexpected observations occur.

---

## 2. Planning Assessment

The Planner evaluates input goals via `assess_complexity()` / `should_plan()`:
- **Direct Execution**: Conversational queries (greetings, simple explanations, single math operations) bypass multi-step planning and proceed directly to action selection.
- **Structured Planning**: Multi-step mathematical comparisons, dependent workflows, text analytics comparisons, and conditional operations receive a structured multi-step plan.

---

## 3. Plan Data Model

A `Plan` consists of ordered `PlanStep` items:

```python
@dataclass
class PlanStep:
    id: int
    description: str
    status: StepStatus  # pending | in_progress | completed | failed | skipped
    tool_name: Optional[str] = None
    result: Optional[Any] = None
    error: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
```

---

## 4. Dynamic Replanning

When a tool call returns an error or unexpected observation:
1. The failing step is marked with `StepStatus.FAILED`.
2. The Planner inserts an adaptive retry or alternative step into the plan.
3. A `plan_updated` event is dispatched to the client SSE stream.
4. The loop proceeds with the revised step sequence, respecting `MAX_RETRIES_PER_ACTION`.
