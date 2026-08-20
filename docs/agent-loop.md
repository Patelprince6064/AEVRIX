# NOVA Agent — Agent Execution Loop (Phase 3)

## 1. Overview

The **Agent Execution Loop** (`agent/core/loop.py`) is the central orchestrator responsible for autonomous multi-step reasoning, action execution, safety enforcement, and event generation in NOVA Agent.

Built from first principles with zero external framework dependencies (no LangChain, CrewAI, or AutoGen), the Agent Loop executes an iterative cycle: **Plan → Act → Observe → Adapt → Finalize**.

---

## 2. Execution Cycle Architecture

```text
                     User Goal / Prompt
                             │
                             ▼
                    ┌─────────────────┐
                    │  Planning Phase │  (Planner.should_plan / create_plan)
                    └────────┬────────┘
                             │
                             ▼
               ┌─────────────────────────────┐
               │    Active Iteration Loop    │ ◄── Timeout / Cancellation Guards
               └─────────────┬───────────────┘
                             │
            ┌────────────────┼────────────────┐
            ▼                ▼                ▼
     Action Selection    Validation      Observation
   (ActionSelector.py)   (Registry)   (AgentExecutor.py)
            │                │                │
            └────────────────┼────────────────┘
                             │
                             ▼
                   [ Action Type Dispatch ]
                 ┌───────────┴───────────┐
                 ▼                       ▼
            TOOL_CALL              FINAL_RESPONSE
                 │                       │
                 ▼                       ▼
           ToolExecutor             Format Content
                 │                       │
                 ▼                       ▼
            Observation           Complete Stream
                 │                       │
                 ▼                       ▼
           Dynamic Replan         Persist Session
```

---

## 3. Lifecycle Events

The loop yields structured `AgentEvent` objects for Server-Sent Events (SSE) streaming and real-time UI updates:

| Event Type | Description |
| :--- | :--- |
| `agent_start` | Initialization of agent execution and state tracking |
| `planning_start` | Assessment of complexity and decomposition |
| `planning_complete` | Structured execution plan formulated |
| `agent_step_start` | Transition into discrete step iteration |
| `action_selected` | Normalized action (`TOOL_CALL`, `REPLAN`, `FINAL_RESPONSE`) selected |
| `tool_call_start` | Invocation parameters and target tool emitted |
| `tool_execution_start` | Execution started on target tool |
| `tool_execution_complete` | Successful tool result recorded |
| `tool_execution_error` | Tool error contained and structured |
| `observation_received` | Standardized observation attached to state |
| `plan_updated` | Dynamic replan triggered to adapt to failures or changes |
| `retry_start` | Step retry initiated |
| `agent_completed` | Task concluded with final text content |
| `agent_failed` | Task failed due to step limits, timeouts, or errors |
| `agent_cancelled` | Task cooperatively aborted by user cancellation token |
| `chunk` | Text delta chunk for live markdown streaming |
| `message_complete` | End of turn marker |

---

## 4. Safety Controls & Bounds

1. **Step Limit (`MAX_AGENT_STEPS: 15`)**: Prevents infinite tool loops.
2. **Tool Call Cap (`MAX_TOOL_CALLS_PER_TURN: 10`)**: Guards against high-frequency tool abuse.
3. **Action Retries (`MAX_RETRIES_PER_ACTION: 2`)**: Limits repeated failures before forcing safe conclusion.
4. **Task Timeout (`AGENT_TIMEOUT_SECONDS: 120.0`)**: Enforces wall-clock execution limits.
5. **Cancellation Token**: Cooperative async event cancellation triggered via `POST /api/agent/{task_id}/cancel`.
