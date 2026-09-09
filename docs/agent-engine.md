# Agent Engine

## Overview

AEVRIX implements an autonomous agent execution lifecycle with planning, tool calling, verification, and adaptive recovery.

## Agent Types

11 specialized agents in `backend/app/agents/`:

| Agent | File | Purpose |
|-------|------|---------|
| `general` | `general_agent.py` | General-purpose tasks |
| `research` | `research_agent.py` | Web research and source analysis |
| `coding` | `coding_agent.py` | Code generation and debugging |
| `data_analysis` | `data_agent.py` | CSV/data analysis and visualization |
| `file` | `file_agent.py` | File management operations |
| `browser` | `browser_agent.py` | Web browsing and interaction |
| `writing` | `writing_agent.py` | Document and content writing |
| `planning` | `planning_agent.py` | Task decomposition and planning |
| `verification` | `verification_agent.py` | Result verification and quality checks |
| `document` | `document_agent.py` | RAG/document-based tasks |
| `computer_use` | `computer_agent.py` | Computer-use automation |

## Agent Lifecycle

All agents extend `BaseAgent` (`backend/app/agents/base.py`) which defines:

```python
class BaseAgent(ABC):
    async def execute(self, task_context: Dict[str, Any]) -> AgentResult
    def can_handle(self, task_description: str) -> float  # confidence 0-1
    def validate_input(self, task_context) -> bool
    def validate_output(self, result: AgentResult) -> bool
```

### Execution Flow

1. **Routing**: `TaskRouter` selects the best agent via `can_handle()` confidence scores
2. **Planning**: For complex tasks, `TaskPlanner` decomposes into subtasks with dependencies
3. **Execution**: `SubTaskExecutor` runs agents with timeout enforcement
4. **Observation**: Results are recorded with tool calls, model calls, and duration
5. **Verification**: Optional verification agent validates outputs
6. **Retry**: Failed tasks retry with backoff up to `max_retries`
7. **Synthesis**: `ResultAggregator` combines multi-agent results

### AgentResult

Every agent returns a structured `AgentResult`:
- `status`: "completed" | "failed" | "cancelled"
- `summary`: Human-readable result text
- `data`: Arbitrary structured data
- `artifacts`: Generated files/artifacts
- `evidence`: Supporting evidence (web sources, citations)
- `model_calls`, `tool_calls`, `execution_seconds`: Resource usage

## Limits & Safety

Configured in `backend/app/core/config.py`:
- `MAX_AGENT_STEPS`: 15 (loop prevention)
- `MAX_TOOL_CALLS_PER_TURN`: 10
- `AGENT_TIMEOUT_SECONDS`: 120
- `TOOL_TIMEOUT_SECONDS`: 30
- `MAX_RETRIES_PER_ACTION`: 2

All agent outputs are sanitized against prompt injection patterns before use as context.
