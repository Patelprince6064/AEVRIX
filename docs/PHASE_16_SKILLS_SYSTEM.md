# Phase 16: Skills System & Capability Management

## Overview
The Skills System provides reusable, higher-level capabilities that compose existing tools, agents, and workflows. Skills are named, versioned capabilities with metadata, permissions, input/output schemas, and execution tracking.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   Skill Discovery                     │
│   User Intent → Skill Matching → Best Skill Selection│
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│                    Skill Executor                     │
│   Route to: Workflow | Multi-Agent | Direct Tool     │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│                   Skill Registry                     │
│   CRUD Operations | DB Persistence | User Isolation  │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│                   Skill Validator                     │
│   Name/Slug/Description/Category/Version Validation  │
│   Prompt Injection Detection | JSON Schema Check     │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│               Database (SQLAlchemy Async)             │
│   SkillDB | SkillExecutionDB Tables                  │
└─────────────────────────────────────────────────────┘
```

## Core Components

### 1. Skill Definition (`skills/definition.py`)
Dataclasses defining skill metadata:
- `SkillDefinition` - core skill definition with all metadata
- `SkillCategory` - enum: research, coding, writing, analysis, general, etc.
- `SkillStatus` - enum: active, disabled, draft
- `SkillOwner` - enum: system, user
- `SkillPermissions` - allowed/denied tools and agents, max call limits

### 2. Skill Validator (`skills/validator.py`)
Validates skill definitions before registration:
- Name: 1-200 chars, alphanumeric + spaces/hyphens/underscores
- Slug: 1-100 chars, lowercase alphanumeric + hyphens
- Description: 10-2000 chars, no injection patterns
- Category: must be valid SkillCategory
- Version: semver format
- Prompt injection detection (SQL injection, code execution, etc.)
- JSON schema validation for input/output schemas

### 3. Skill Discovery (`skills/discovery.py`)
Intent-based skill matching:
- Keyword extraction from user queries
- Weighted scoring: keywords (40%), description (25%), category (20%), tags (15%)
- Auto-select if confidence > threshold (default 0.15)
- Fuzzy matching with token overlap

### 4. Skill Registry (`skills/registry.py`)
Persistent skill storage with DB backing:
- CRUD operations (create, read, update, delete)
- User isolation (users can only see their own skills + system skills)
- Slug uniqueness per user
- Enable/disable skills
- Dependency checking (required tools/agents must exist)
- Permission checking (allowed tools/agents validation)
- `_upsert_skill()` for DB persistence

### 5. Skill Executor (`skills/executor.py`)
Routes skill execution to appropriate backend:
- **Workflow**: if `workflow_id` is set, delegate to workflow engine
- **Multi-Agent**: if `required_agents` has 2+ agents, use orchestration
- **Direct Tool**: otherwise, execute tools directly
- SSE event streaming for progress
- Execution record tracking in DB
- Recursion protection (max_depth)
- Timeout enforcement

## Built-in System Skills (7)

| Skill | Category | Description |
|-------|----------|-------------|
| `sys-deep-research` | research | Multi-source research with verification |
| `sys-software-development` | coding | Full dev lifecycle: plan → implement → test → review |
| `sys-document-analysis` | analysis | Extract insights from documents |
| `sys-data-analysis` | analysis | Data analysis with visualization |
| `sys-code-debugging` | coding | Systematic debugging with root cause analysis |
| `sys-verification` | general | Multi-angle fact verification |
| `sys-content-writing` | writing | High-quality content creation with research |

## Database Schema

### `skills` table
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| user_id | UUID (nullable) | NULL = system skill |
| name | VARCHAR(200) | Display name |
| slug | VARCHAR(200) | URL-safe identifier |
| description | TEXT | Detailed description |
| category | VARCHAR(50) | Skill category |
| version | VARCHAR(20) | Semantic version |
| status | VARCHAR(20) | active/disabled/draft |
| owner | VARCHAR(50) | system/user |
| configuration | JSON | Skill configuration |
| required_tools | JSON | Tool dependencies |
| required_agents | JSON | Agent dependencies |
| workflow_id | UUID (nullable) | Linked workflow |
| permissions | JSON | Access permissions |
| input_schema | JSON | Input JSON schema |
| output_schema | JSON | Output JSON schema |
| is_system | BOOLEAN | System vs user skill |
| enabled | BOOLEAN | Active state |
| max_depth | INTEGER | Max recursion depth |
| max_retries | INTEGER | Max retry attempts |
| timeout_seconds | FLOAT | Execution timeout |

### `skill_executions` table
| Column | Type | Description |
|--------|------|-------------|
| id | UUID | Primary key |
| skill_id | UUID | FK to skills |
| skill_version | VARCHAR(20) | Version executed |
| user_id | UUID | Executing user |
| status | VARCHAR(20) | queued/running/completed/failed |
| input_data | JSON | Execution input |
| output_data | JSON | Execution output |
| error_message | TEXT | Error details |
| duration_ms | FLOAT | Execution time |
| agent_calls | INTEGER | Agent invocations |
| tool_calls | INTEGER | Tool invocations |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/skills` | Create a new skill |
| GET | `/api/skills` | List user's skills |
| GET | `/api/skills/{id}` | Get skill by ID |
| PUT | `/api/skills/{id}` | Update skill |
| DELETE | `/api/skills/{id}` | Delete skill |
| POST | `/api/skills/{id}/enable` | Enable skill |
| POST | `/api/skills/{id}/disable` | Disable skill |
| POST | `/api/skills/{id}/execute` | Execute skill |
| POST | `/api/skills/{id}/stream` | Stream skill execution |
| POST | `/api/skills/discover` | Discover skills from intent |
| POST | `/api/skills/validate` | Validate skill definition |
| POST | `/api/skills/initialize-system` | Register built-in skills |

## Permissions Model

```python
SkillPermissions(
    allowed_tools=["web_search", "open_url"],    # Whitelist
    denied_tools=["file_delete", "python_execute"], # Blacklist
    allowed_agents=["research", "writing"],        # Agent access
    denied_agents=["computer_use"],                # Agent deny
    max_model_calls=30,                           # Rate limit
    max_tool_calls=20,                            # Rate limit
)
```

## Integration Points

### Existing Systems
- **Tools**: Skills can require specific tools
- **Agents**: Skills can orchestrate multiple agents
- **Workflows**: Skills can delegate to workflows via `workflow_id`
- **Memory**: Skills have access to memory system
- **RAG**: Skills can use knowledge base

### Frontend
- Skills page with list/detail/create/execute views
- Skill discovery search
- Execution history
- Enable/disable toggles

## Security

- User isolation: users only see their own skills + system skills
- Slug uniqueness per user (not global)
- Prompt injection detection in descriptions
- Permission checking before execution
- Max recursion depth enforcement
- Timeout enforcement

## Configuration

```python
MAX_SKILLS_PER_USER = 50
MAX_SKILL_EXECUTIONS = 1000
MAX_SKILL_DEPTH = 3
MAX_SKILL_CONCURRENT = 5
SKILL_EXECUTION_TIMEOUT = 300
SKILL_DISCOVERY_CONFIDENCE_THRESHOLD = 0.15
ENABLE_SKILL_DISCOVERY = True
ENABLE_SKILL_AUTO_SELECT = True
SKILL_AUDIT_LOG_RETENTION_DAYS = 90
```
