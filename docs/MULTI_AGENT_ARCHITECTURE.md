# AEVRIX Multi-Agent Architecture

## Overview

AEVRIX evolved from a single-agent system to a **controlled multi-agent orchestration architecture** in Phase 14. The system follows the pattern:

```
PLAN → DELEGATE → ACT → OBSERVE → VERIFY → SYNTHESIZE
```

The central AEVRIX orchestrator dynamically determines which specialized agents are required, manages dependencies between subtasks, and supports parallel execution of independent tasks.

## Architecture

```
                         USER
                           │
                           ▼
                        AEVRIX
                           │
                           ▼
                    ORCHESTRATOR
                           │
                           ▼
                     TASK PLANNER
                           │
                           ▼
                    AGENT REGISTRY
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
   RESEARCH AGENT    CODING AGENT    DOCUMENT AGENT
          │                │                │
          ▼                ▼                ▼
      WEB SEARCH       PYTHON/CODE         RAG
          │                │                │
          └────────────────┼────────────────┘
                           ▼
                  VERIFICATION AGENT
                           │
                           ▼
                     RESULT SYNTHESIS
                           │
                           ▼
                     FINAL RESPONSE
```

## Core Components

### Agent Registry (`backend/app/agents/registry.py`)

The Agent Registry manages all registered agents. Each agent registers itself with:
- Unique agent ID
- Capabilities (machine-readable tags)
- Allowed tools (least-privilege)
- Fallback agent
- Enabled/disabled state

```python
registry = AgentRegistry()
agent = registry.get_agent("research")
capable = registry.find_capable_agents("Research AI frameworks")
best = registry.find_best_agent("Write Python code")
```

### Standard Agent Contract (`backend/app/agents/base.py`)

Every agent must implement the `BaseAgent` abstract class:

| Field | Description |
|-------|-------------|
| `agent_id` | Unique identifier |
| `name` | Human-readable name |
| `description` | What the agent does |
| `capabilities` | Machine-readable capability tags |
| `allowed_tools` | Tools this agent may use (least-privilege) |
| `permission_level` | Security level (SAFE/RESTRICTED) |
| `max_timeout` | Maximum execution time |
| `max_retries` | Maximum retry attempts |
| `fallback_agent_id` | Agent to use if this one is disabled |
| `enabled` | Whether the agent is active |

Methods:
- `execute(task_context) → AgentResult` — Execute a task
- `can_handle(task_description) → float` — Confidence score (0.0–1.0)
- `validate_input(task_context) → bool` — Validate input
- `validate_output(result) → bool` — Validate output

### Orchestrator (`backend/app/orchestration/orchestrator.py`)

The central controller that:
1. Analyzes user requests
2. Determines if multi-agent orchestration is needed
3. Creates execution plans with task decomposition
4. Manages dependencies between subtasks
5. Dispatches subtasks to appropriate agents
6. Supports parallel execution of independent tasks
7. Handles failures, retries, and timeouts
8. Synthesizes results into a unified response

### Task Graph (`backend/app/orchestration/task_graph.py`)

A directed acyclic graph (DAG) representing task dependencies:
- **TaskNode**: Individual subtask with agent type, status, priority
- **TaskEdge**: Dependency relationship between tasks
- **TaskStatus**: PENDING, QUEUED, RUNNING, WAITING, COMPLETED, FAILED, CANCELLED, BLOCKED, RETRYING
- **Cycle detection**: Prevents circular dependencies
- **Topological sort**: Determines execution order

### Task Planner (`backend/app/orchestration/task_planner.py`)

Decomposes complex tasks into subtasks:
- Detects task domains (research, coding, document, verification)
- Creates subtask specifications with agent hints
- Adds dependency edges based on task relationships
- Adds verification as final step for multi-agent plans

### Task Router (`backend/app/orchestration/task_router.py`)

Routes task descriptions to appropriate agents:
- Keyword-based domain detection
- Confidence scoring via agent `can_handle()` methods
- Multi-agent detection (multiple domains → orchestration)
- Fallback to general agent

### SubTaskExecutor (`backend/app/orchestration/executor.py`)

Dispatches individual subtasks to agents:
- Resolves agent with fallback chain
- Enforces tool permissions (least-privilege)
- Prevents permission escalation
- Executes with timeout protection
- Validates input and output

### Result Aggregator (`backend/app/orchestration/aggregator.py`)

Collects and merges multi-agent results:
- Combines completed task outputs
- Resolves conflicts between agent results
- Produces unified response

### Context Manager (`backend/app/orchestration/context_manager.py`)

Controls what data each agent receives:
- Builds per-agent context with task details
- Passes dependency outputs (completed upstream tasks)
- Restricts context to safe keys only
- Prevents data leakage between agents

### Task Scheduler (`backend/app/orchestration/scheduler.py`)

Manages task scheduling and concurrency:
- Respects max concurrent agent limits
- Prioritizes tasks by priority level
- Detects timed-out tasks
- Manages running task lifecycle

### Cancellation Manager (`backend/app/orchestration/cancellation.py`)

Provides cooperative cancellation:
- Registers tasks for cancellation
- Signals cancellation to running agents
- Cascades cancellation to dependent tasks

### Approval Manager (`backend/app/orchestration/approval_manager.py`)

Manages human-in-the-loop approvals:
- Requests approval for high-risk actions
- Auto-expires after configurable timeout
- Tracks approval history

## Specialized Agents

### Research Agent
- **Capabilities**: web_research, source_analysis, citations, web_search
- **Tools**: web_search, open_url, extract_page, calculator, current_time, file_read, memory_search
- **Responsibilities**: Web search, source collection, analysis, summarization

### Coding Agent
- **Capabilities**: code_generation, code_debugging, python_execution, testing
- **Tools**: python_execute, python_analyze, file_read, file_list, file_search, calculator, current_time
- **Responsibilities**: Code generation, execution, debugging, testing

### Document Agent
- **Capabilities**: document_search, rag, source_retrieval, document_analysis
- **Tools**: document_search, file_read, file_list, file_info, memory_search
- **Responsibilities**: RAG-based document retrieval, semantic search, grounded answering

### Verification Agent
- **Capabilities**: verification, fact_checking, result_validation, audit
- **Tools**: python_execute, python_analyze, calculator, file_read, memory_search, web_search
- **Responsibilities**: Fact checking, claim verification, consistency checking

### General Agent
- **Capabilities**: general, reasoning, conversation
- **Tools**: All tools (broad access as fallback)
- **Responsibilities**: General-purpose tasks

## Security Controls

### Tool Permissions (Least-Privilege)
Each agent has a fixed set of allowed tools. The executor enforces these permissions:
- Agents cannot use tools outside their allowed list
- Agents cannot request additional permissions at runtime
- Permission level is locked per agent

### Prompt Injection Defense
Agent outputs, web results, and document content are treated as **untrusted data**:
- Injection patterns are detected and redacted
- Agent outputs never override system instructions
- Document content never overrides system instructions

### Loop Prevention
- **Max orchestration steps** (configurable, default 12)
- **Max LLM calls per orchestration** (configurable, default 20)
- **Visited-state tracking** prevents duplicate execution states
- **Per-agent call limits** prevent agent abuse
- **Cycle detection** in task graph prevents circular dependencies

### Cost Controls
- Max agents per task (configurable, default 6)
- Max steps per orchestration (configurable, default 12)
- Max LLM calls per orchestration (configurable, default 20)
- Per-agent timeout (configurable, default 120s)
- Per-task timeout (configurable, default 600s)

### User Isolation
- All orchestration tasks belong to an authenticated user
- User A cannot access User B's documents, RAG chunks, embeddings, memory, or task results
- Context manager restricts data sharing to safe keys only

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/tasks` | Create and execute orchestrated task |
| GET | `/api/tasks/{task_id}` | Get task details with subtasks |
| GET | `/api/tasks/{task_id}/status` | Get task status with progress |
| GET | `/api/tasks/{task_id}/agents` | Get agent execution details |
| GET | `/api/tasks/{task_id}/tree` | Get task dependency tree |
| GET | `/api/tasks/{task_id}/results` | Get aggregated results |
| GET | `/api/tasks/{task_id}/timeline` | Get task timeline |
| POST | `/api/tasks/{task_id}/cancel` | Cancel a running task |
| GET | `/api/tasks/{task_id}/approvals` | Get pending approvals |
| POST | `/api/tasks/approvals/{id}/approve` | Approve action |
| POST | `/api/tasks/approvals/{id}/reject` | Reject action |

## Configuration

Key settings in `backend/app/core/config.py`:

```python
ENABLE_MULTI_AGENT: bool = True
ENABLE_LLM_ORCHESTRATION: bool = True
ORCHESTRATION_MAX_AGENTS_PER_TASK: int = 6
ORCHESTRATION_MAX_STEPS: int = 12
ORCHESTRATION_MAX_LLM_CALLS: int = 20
ORCHESTRATION_AGENT_TIMEOUT: float = 120.0
ORCHESTRATION_VERIFICATION_ENABLED: bool = True
ORCHESTRATION_AUTO_ROUTE: bool = True
ORCHESTRATION_COMPLEXITY_THRESHOLD: float = 0.6
```

## Limitations

1. **LLM dependency**: Task decomposition uses heuristic-based planning (not LLM-based decomposition by default) for reliability without API keys
2. **No cross-agent learning**: Agents do not learn from each other's results within a session
3. **Single orchestrator**: Orchestration is single-threaded per task (parallelism is at subtask level)
4. **No persistent agent state**: Agents are stateless between tasks
5. **Verification is best-effort**: The verification agent may not catch all issues
