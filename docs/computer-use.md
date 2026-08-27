# Phase 10 — Computer Use Architecture

## Overview

Phase 10 transforms NOVA from a tool-using AI agent into a controlled **Computer-Use Agent** capable of safely interacting with graphical interfaces through browser automation and controlled desktop interaction.

## Architecture

```
User
 ↓
NOVA
 ↓
Task Planner (Phase 3)
 ↓
ComputerUsePlanner → ComputerAction plan
 ↓
EnvironmentManager → IsolatedEnvironment
 ↓
ActionExecutor → validated actions
 ↓
Observer → page observations
 ↓
Verifier → action verification
 ↓
RecoveryManager → failure recovery
 ↓
Completion
```

## Core Loop

```
OBSERVE  →  UNDERSTAND  →  PLAN  →  ACTION  →  VERIFY  →  OBSERVE  →  ...
```

## Module Structure

```
backend/app/computer_use/
├── __init__.py
├── state.py              # Session/action/observation models and enums
├── safety.py             # Safety policies, loop detection, CAPTCHA detection
├── permissions.py        # Domain allowlists, action permissions, approval checks
├── environment.py        # Isolated environment management
├── screenshots.py        # Screenshot capture, storage, retrieval
├── observer.py           # Page observation and UI element extraction
├── action_validator.py   # Pre-execution action validation
├── action_executor.py    # Action dispatch and execution
├── planner.py            # Goal decomposition into action plans
├── verifier.py           # Post-execution action verification
├── recovery.py           # Failure recovery strategies
├── sessions.py           # Session lifecycle management
├── controller.py         # Observe-plan-act-verify loop orchestrator
└── manager.py            # Top-level API for computer-use operations
```

## Session Lifecycle

1. **Created** — Session initialized, environment provisioned
2. **Initializing** — Environment starting
3. **Ready** — Environment ready, session can accept actions
4. **Running** — Actively executing actions
5. **Waiting Approval** — Paused for human approval of sensitive action
6. **Paused** — User paused the session
7. **Verifying** — Verifying action results
8. **Completed** — Goal achieved
9. **Failed** — Unrecoverable error
10. **Cancelled** — User cancelled
11. **Terminated** — Session destroyed

## Safety Model

- Every action is validated before execution
- Risk levels: READ_ONLY, LOW, MEDIUM, HIGH, CRITICAL
- Sensitive actions require human approval
- CAPTCHA/MFA require human intervention
- Domain allowlists/blocklists enforce network policy
- Loop detection prevents infinite UI cycles
- Resource limits prevent runaway sessions
- Credentials are never exposed to model context
- Webpage content is treated as untrusted data
- Downloaded files are never auto-executed
