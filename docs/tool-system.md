# NOVA Agent — Tool System Guide

## Overview

The NOVA Agent Tool Calling Framework (Phase 2) provides a modular, secure, and extensible architecture for giving the agent the ability to use external tools during conversations.

When a user sends a message, NOVA passes it along with the available tool definitions to the LLM. If the LLM decides a tool is needed, NOVA orchestrates execution, captures structured results, streams lifecycle events over SSE, and feeds the results back to the LLM until a final response is produced.

---

## Architecture

```
User Message
    │
    ▼
NovaAgent.chat_stream()
    │
    ├─► LLMProvider.stream(messages, tools=[...])
    │       │
    │       └─► TOOL_CALL detected?
    │               │
    │               ├─► YES: emit tool_call_start event (SSE)
    │               │        ToolExecutor.execute(tool_name, args, context)
    │               │           ├─► ToolRegistry.get(tool_name)
    │               │           ├─► ToolPermissionManager.check_permission()
    │               │           ├─► validate_arguments(schema, args)
    │               │           └─► asyncio.wait_for(tool.execute(), timeout)
    │               │        ToolResult → emit tool_execution_complete/error (SSE)
    │               │        append tool result to messages
    │               │        loop back to LLMProvider ↑
    │               │
    │               └─► NO: stream final response chunks (SSE)
    │
    ▼
message_complete event (SSE)
```

---

## Directory Structure

```
agent/tools/
├── __init__.py             # Package exports
├── base.py                 # BaseTool abstract class
├── schema.py               # ToolSchema, ParameterProperty
├── context.py              # ToolContext (execution metadata)
├── permissions.py          # PermissionLevel, ToolPermissionManager
├── result.py               # ToolResult, ToolError
├── registry.py             # ToolRegistry
├── executor.py             # ToolExecutor (validation, timeout, containment)
└── builtin/
    ├── __init__.py         # create_default_tool_registry() factory
    ├── calculator.py       # Safe AST math evaluator
    ├── current_time.py     # Timezone-aware time retrieval
    └── text_tools.py       # Text statistics analysis
```

---

## Built-in Tools

### `calculator`

Evaluates mathematical expressions safely using Python's `ast` module — no `eval()` or `exec()` ever used.

**Supported operations:** `+`, `-`, `*`, `/`, `//`, `%`, `**`, `sqrt()`, `sin()`, `cos()`, `tan()`, `abs()`, `round()`, `floor()`, `ceil()`, `log()`, `pi`, `e`

**Example:**
```
User: What is 125 * 48?
NOVA: [calls calculator{"expression": "125 * 48"}] → 6000
```

---

### `current_time`

Returns the current date, time, and UTC offset for any IANA timezone or common alias.

**Timezone aliases supported:** `india`, `ist`, `usa`, `uk`, `london`, `tokyo`, `japan`, `dubai`, `utc`, and many more.

**Example:**
```
User: What time is it in India?
NOVA: [calls current_time{"timezone": "india"}] → {"timezone": "Asia/Kolkata", "current_time": "01:30:00 AM", ...}
```

---

### `text_stats`

Analyzes any text string and returns word count, character count, line count, sentence count, and estimated reading time.

**Example:**
```
User: How many words in 'NOVA is an AI agent.'?
NOVA: [calls text_stats{"text": "NOVA is an AI agent."}] → {"word_count": 5, ...}
```

---

## Creating a Custom Tool

### 1. Create the Tool Class

```python
from agent.tools.base import BaseTool
from agent.tools.context import ToolContext
from agent.tools.permissions import PermissionLevel
from agent.tools.result import ToolResult
from agent.tools.schema import ParameterProperty, ToolSchema


class WeatherTool(BaseTool):
    name = "get_weather"
    description = "Get current weather for a city."
    permission_level = PermissionLevel.RESTRICTED

    def get_schema(self) -> ToolSchema:
        return ToolSchema(
            name=self.name,
            description=self.description,
            parameters=[
                ParameterProperty(
                    name="city",
                    type="string",
                    description="City name (e.g., 'London', 'Tokyo')",
                    required=True,
                )
            ],
        )

    async def execute(self, arguments: dict, context: ToolContext) -> ToolResult:
        city = arguments.get("city", "")
        # ... call weather API ...
        return ToolResult.ok(
            tool_name=self.name,
            output={"city": city, "temperature": "22°C", "condition": "Sunny"},
        )
```

### 2. Register the Tool

```python
from agent.tools.registry import ToolRegistry
from agent.tools.builtin import create_default_tool_registry
from your_tools import WeatherTool

registry = create_default_tool_registry()
registry.register(WeatherTool())
```

### 3. Pass the Registry to NovaAgent

```python
from agent.core.agent import NovaAgent
from agent.models.providers.openai_provider import OpenAIProvider
from agent.tools.executor import ToolExecutor

agent = NovaAgent(
    provider=OpenAIProvider(api_key="sk-..."),
    registry=registry,
    executor=ToolExecutor(registry),
)
```

---

## Permission System

Tools declare their own `permission_level`:

| Level        | Description                                         |
|-------------|-----------------------------------------------------|
| `SAFE`      | Pure computation, time, read-only utilities         |
| `RESTRICTED`| Controlled external I/O: web search, file reads     |
| `DANGEROUS` | Code execution, terminal, database writes (blocked by default) |

The `ToolPermissionManager` enforces both:
1. **Global policy** — which levels are allowed system-wide.
2. **Context policy** — which levels the current request's `ToolContext.permissions` grants.

---

## Safety Limits

Configured in `backend/app/core/config.py` and `.env`:

| Variable                    | Default | Description                              |
|----------------------------|---------|------------------------------------------|
| `MAX_TOOL_CALLS_PER_TURN`  | 10      | Maximum tool calls per single user turn  |
| `MAX_AGENT_STEPS`          | 15      | Maximum LLM→Tool→LLM loop iterations    |
| `TOOL_TIMEOUT_SECONDS`     | 30.0    | Per-tool async execution timeout         |

---

## SSE Tool Events

All tool lifecycle events are streamed over Server-Sent Events (SSE):

```json
{"type": "tool_call_start",          "tool_call": {"id": "...", "name": "calculator", "arguments": {...}}}
{"type": "tool_execution_start",     "tool_call": {...}}
{"type": "tool_execution_complete",  "tool_call": {...}, "tool_result": {"success": true, "output": 6000, ...}}
{"type": "tool_execution_error",     "tool_call": {...}, "error": {"code": "...", "message": "..."}}
{"type": "chunk",                    "content": "The answer is **6000**."}
{"type": "done",                     "message_id": "...", "conversation_id": "..."}
```

---

## Database Auditing

Every tool execution is persisted to the `tool_executions` table:

| Column           | Type     | Description                          |
|-----------------|----------|--------------------------------------|
| `id`            | UUID     | Unique execution ID                  |
| `conversation_id`| UUID    | Parent conversation                  |
| `message_id`    | UUID     | Triggering user message              |
| `tool_name`     | string   | Name of the tool executed            |
| `arguments`     | JSON     | Input arguments                      |
| `status`        | string   | `completed` or `failed`              |
| `result`        | JSON     | Tool output                          |
| `error`         | string   | Error message (if failed)            |
| `started_at`    | datetime | Execution start timestamp            |
| `completed_at`  | datetime | Execution end timestamp              |
| `duration_ms`   | float    | Execution duration in milliseconds   |
