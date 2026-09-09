# Tool System

## Overview

AEVRIX agents invoke tools through a controlled tool gateway. All tool calls pass through security validation before execution.

## Tool Gateway

`backend/app/security/tool_gateway.py` enforces:
- **Policy engine checks**: Risk level assessment per tool
- **Input validation**: Schema-based argument validation
- **Secret redaction**: API keys and secrets stripped from logs
- **Audit logging**: Every tool invocation is recorded
- **Timeout enforcement**: Per-tool execution timeout

## Available Tools

Agents have access to these tool categories:

| Tool | Description | Agent |
|------|-------------|-------|
| Web Search | DuckDuckGo/Tavily search | research, browser |
| Python Execution | Sandboxed code execution | coding, data_analysis |
| Browser Automation | Playwright page interaction | browser, computer_use |
| File Operations | Read/write/upload/download | file, document |
| Document Generation | PDF/DOCX/XLSX/PPTX creation | writing, document |

## Security Sandbox

`backend/app/security/sandbox_policy.py` defines execution constraints:

- **Network**: deny, allowlist, allow_all
- **Filesystem**: read_only, isolated, restricted, full
- **CPU/Memory**: Configurable limits
- **Timeout**: Per-execution time limit
- **Module allowlist/blocklist**: Controls available Python modules
- **Builtin blocklist**: Blocks `eval`, `exec`, `__import__`, `compile`

Predefined policies: `DEFAULT_SANDBOX`, `HIGH_SECURITY_SANDBOX`, `UNTRUSTED_SANDBOX`

## Code Execution Flow

1. Agent requests Python code execution
2. `SandboxPolicyValidator.validate_code()` checks for blocked patterns
3. Isolated workspace is created with restricted permissions
4. Code runs in restricted environment with timeout
5. Output is captured and returned to agent
6. Generated files are tracked in `generated_files` table

## Configuration

Key settings:
- `TOOL_TIMEOUT_SECONDS`: 30 (default)
- `CODE_EXECUTION_TIMEOUT_SECONDS`: 30
- `CODE_MEMORY_LIMIT_MB`: 512
- `SANDBOX_NETWORK_ENABLED`: false
- `MAX_TOOL_CALLS_PER_TURN`: 10
