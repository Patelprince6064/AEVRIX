# AEVRIX Multi-Agent Architecture — Phase 14

## Overview

AEVRIX evolved from a single-agent architecture to a controlled multi-agent system where specialized agents collaborate under a central orchestrator. Each agent has defined responsibilities, controlled tools, structured I/O, and lifecycle management.

## Architecture

```
                         USER
                           │
                           ▼
                        AEVRIX
                           │
                     ┌─────┴─────┐
                     │           │
                Single-Agent  Multi-Agent
                (simple)      (complex)
                     │           │
                     ▼           ▼
               NovaAgent    ORCHESTRATOR
                     │           │
                     ▼      ┌────┼────┐
               Response     │    │    │
                           ▼    ▼    ▼
                       Research Coding Document
                       Agent   Agent  Agent
                           │    │    │
                           └────┼────┘
                                ▼
                         Verification Agent
                                │
                                ▼
                         Result Synthesis
                                │
                                ▼
                         Final Response
```

## Components

### 1. Agent Registry (`backend/app/agents/registry.py`)

Central registry for all specialized agents.

```python
AgentRegistry
  ├── register_agent(agent)
  ├── get_agent(agent_id) → BaseAgent
  ├── list_agents() → List[BaseAgent]
  ├── find_capable_agents(task) → List[Tuple[BaseAgent, float]]
  └── find_best_agent(task) → BaseAgent
```

**Registered Agents (11):**
| Agent | ID | Purpose |
|-------|----|---------|
| GeneralAgent | `general` | Default fallback for any task |
| ResearchAgent | `research` | Web search, source analysis |
| CodingAgent | `coding` | Code generation, Python execution |
| DataAnalysisAgent | `data_analysis` | CSV analysis, statistics |
| FileAgent | `file` | File management, document ops |
| BrowserAgent | `browser` | Web browsing automation |
| WritingAgent | `writing` | Content creation, summarization |
| PlanningAgent | `planning` | Task decomposition |
| VerificationAgent | `verification` | Result verification, fact-checking |
| DocumentAgent | `document` | RAG, document retrieval |
| ComputerUseAgent | `computer_use` | Desktop/browser automation |

### 2. Agent Base Class (`backend/app/agents/base.py`)

Every agent implements this interface:

```python
class BaseAgent(ABC):
    agent_id: str
    name: str
    description: str
    capabilities: List[str]
    allowed_tools: List[str]
    permission_level: str
    
    async def execute(task_context: Dict) → AgentResult
    def can_handle(task_description: str) → float
    def validate_input(task_context: Dict) → bool
    def validate_output(result: AgentResult) → bool
```

### 3. Agent Factory (`backend/app/agents/agent_factory.py`)

Creates NovaAgent instances with restricted tool registries:

```python
create_agent_nova(
    system_prompt="...",
    allowed_tools=["web_search", "open_url"],
    settings=...,
    max_steps=10,
    agent_timeout=120.0,
)
```

Each specialized agent wraps a NovaAgent with:
- **Restricted tools** — only tools relevant to the agent's role
- **Custom system prompt** — instructions specific to the agent's capabilities
- **Configured limits** — appropriate step/timeout limits
- **Shared LLM provider** — uses the same backend configuration

### 4. Orchestrator (`backend/app/orchestration/orchestrator.py`)

Central controller for multi-agent task execution.

**Responsibilities:**
1. Analyze user task complexity
2. Determine if multi-agent is needed
3. Decompose complex tasks into subtasks
4. Build dependency graph
5. Route subtasks to appropriate agents
6. Execute agents (parallel when independent)
7. Track state and handle failures
8. Verify results
9. Synthesize final response

**Flow:**
```
USER TASK
  ↓
TASK ANALYSIS
  ↓
PLAN CREATION
  ↓
AGENT SELECTION
  ↓
DEPENDENCY GRAPH
  ↓
EXECUTION (parallel where possible)
  ↓
VERIFICATION
  ↓
SYNTHESIS
  ↓
FINAL RESPONSE
```

### 5. Task Graph (`backend/app/orchestration/task_graph.py`)

DAG-based dependency management:

```python
TaskGraph
  ├── add_node(TaskNode)
  ├── add_edge(task_id, depends_on_id)
  ├── get_ready_tasks() → List[TaskNode]
  ├── mark_completed(task_id)
  ├── mark_failed(task_id)
  ├── is_complete() → bool
  ├── has_failures() → bool
  ├── topological_sort() → List[str]
  └── _detect_cycle() → bool
```

**Task States:** PENDING → QUEUED → RUNNING → COMPLETED / FAILED / CANCELLED

### 6. Task Router (`backend/app/orchestration/task_router.py`)

Maps task descriptions to agents via keyword matching:

```python
TaskRouter
  ├── route(description) → (agent_id, confidence)
  ├── needs_multi_agent(description) → bool
  └── suggest_decomposition(description) → List[Dict]
```

### 7. Context Manager (`backend/app/orchestration/context_manager.py`)

Controls what data each agent receives:

```python
ContextManager
  ├── build_context(node, graph, additional_context) → Dict
  └── prepare_aggregation_context(graph, user_goal) → Dict
```

**Security:** Only passes safe keys (`conversation_id`, `user_id`, `memory_service`) to agents.

### 8. Result Aggregator (`backend/app/orchestration/aggregator.py`)

Collects and merges multi-agent outputs:

```python
ResultAggregator
  ├── aggregate(graph, user_goal) → Dict
  └── resolve_conflicts(results) → List[Dict]
```

### 9. Scheduler (`backend/app/orchestration/scheduler.py`)

Manages concurrency and timeouts:

```python
TaskScheduler
  ├── schedule_ready_tasks(graph) → List[TaskNode]
  ├── check_timeouts(graph) → List[str]
  ├── cancel_task(task_id) → bool
  └── can_start_new() → bool
```

### 10. Cancellation Manager (`backend/app/orchestration/cancellation.py`)

Cooperative cancellation via `asyncio.Event`.

### 11. Approval Manager (`backend/app/orchestration/approval_manager.py`)

Human-in-the-loop approval for sensitive actions.

## Specialized Agents

### Research Agent
- **Tools:** web_search, open_url, extract_page, calculator, current_time
- **System Prompt:** Focused on web research and source collection
- **Capabilities:** web_research, source_analysis, citations

### Coding Agent
- **Tools:** python_execute, python_analyze, file_read, calculator
- **System Prompt:** Focused on code generation and testing
- **Capabilities:** code_generation, code_debugging, python_execution

### Document Agent
- **Tools:** document_search, file_read, file_list, file_info
- **System Prompt:** Focused on RAG and document-grounded answering
- **Capabilities:** document_search, rag, source_retrieval

### Verification Agent
- **Tools:** python_execute, python_analyze, calculator, web_search
- **System Prompt:** Focused on fact-checking and validation
- **Capabilities:** verification, fact_checking, result_validation

## Agent Communication

Agents communicate through **structured context** passed by the orchestrator:

```python
{
    "task": "Research AI frameworks",
    "task_id": "uuid",
    "user_id": "user123",
    "conversation_id": "conv456",
    "dependency_outputs": {
        "dep_task_id": {
            "agent_type": "research",
            "outputs": { ... }
        }
    }
}
```

**No global variables. No direct agent-to-agent communication.**

## Security Controls

### Tool Permissions
Each agent has a restricted set of tools. The orchestrator enforces least-privilege:

| Agent | Tools | Denied |
|-------|-------|--------|
| Research | web, url | code execution, file write |
| Coding | python, files | web, browser |
| Document | document_search, files | code, web |
| Verification | python, web, files | file write, delete |

### User Isolation
- Every task carries `user_id`
- Memory and document access scoped to user
- No cross-user data access

### Prompt Injection Defense
- Agent outputs treated as untrusted data
- System prompts maintain control
- Document content flagged as reference material

## Configuration

### Phase 14 Settings (`backend/app/core/config.py`)

```python
ENABLE_LLM_ORCHESTRATION: bool = True
ENABLE_DOCUMENT_AGENT: bool = True
ENABLE_VERIFICATION_AGENT: bool = True
ORCHESTRATION_MAX_AGENTS_PER_TASK: int = 6
ORCHESTRATION_MAX_STEPS: int = 12
ORCHESTRATION_MAX_LLM_CALLS: int = 20
ORCHESTRATION_AGENT_TIMEOUT: float = 120.0
ORCHESTRATION_VERIFICATION_ENABLED: bool = True
ORCHESTRATION_AUTO_ROUTE: bool = True
ORCHESTRATION_COMPLEXITY_THRESHOLD: float = 0.6
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/tasks` | POST | Create and execute orchestrated task |
| `/api/tasks/{id}` | GET | Get task details with subtasks |
| `/api/tasks/{id}/status` | GET | Get task status with progress |
| `/api/tasks/{id}/agents` | GET | Get agent execution details |
| `/api/tasks/{id}/tree` | GET | Get task dependency tree |
| `/api/tasks/{id}/results` | GET | Get aggregated results |
| `/api/tasks/{id}/timeline` | GET | Get task timeline |
| `/api/tasks/{id}/cancel` | POST | Cancel running task |
| `/api/tasks/{id}/approvals` | GET | Get pending approvals |
| `/api/tasks/approvals/{id}/approve` | POST | Approve action |
| `/api/tasks/approvals/{id}/reject` | POST | Reject action |

## SSE Event Types

| Event | Description |
|-------|-------------|
| `orchestration_started` | Orchestration begins |
| `planning_started` | Task analysis begins |
| `planning_completed` | Plan created with agents |
| `execution_started` | Agent execution begins |
| `task_started` | Individual agent started |
| `task_completed` | Agent finished successfully |
| `task_failed` | Agent failed |
| `task_retrying` | Agent retrying |
| `verification_started` | Verification phase |
| `verification_completed` | Verification done |
| `aggregation_started` | Results being merged |
| `orchestration_completed` | All done |
| `orchestration_failed` | Orchestration error |

## Cost Controls

- `ORCHESTRATION_MAX_AGENTS_PER_TASK`: Limits agents per task (default: 6)
- `ORCHESTRATION_MAX_LLM_CALLS`: Limits LLM calls per orchestration (default: 20)
- `ORCHESTRATION_MAX_STEPS`: Limits orchestration steps (default: 12)
- `ORCHESTRATION_AGENT_TIMEOUT`: Per-agent timeout (default: 120s)
- `MAX_TASK_DURATION`: Full task timeout (default: 600s)
- Retry limits prevent infinite loops

## Loop Prevention

- Task graph has cycle detection (DFS)
- Max iteration limits on orchestrator
- Consecutive same-tool detection in agents
- Timeout protection on all async operations
- Retry counters with maximum limits

## Limitations

1. Each agent creates a separate NovaAgent instance (resource cost)
2. Multi-agent tasks use more LLM calls than single-agent
3. Verification adds latency but improves quality
4. Keyword-based routing may not always select optimal agent
5. Parallel execution limited by `MAX_CONCURRENT_AGENTS`
