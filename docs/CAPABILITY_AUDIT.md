# AEVRIX Capability Audit

## Current Capabilities

| Capability | Status | Phase |
|------------|--------|-------|
| Chat | PASS | Phase 1-2 |
| Context | PASS | Phase 1-2 |
| Memory | PASS | Phase 6 |
| Memory (Advanced) | PASS | Phase 17 |
| Planning | PASS | Phase 3 |
| Tool Calling | PASS | Phase 3 |
| Web Search | PASS | Phase 4 |
| Python | PASS | Phase 5 |
| Code Execution | PASS | Phase 5 |
| Code Debugging | PASS | Phase 5 |
| Verification | PASS | Phase 7 |
| Authentication | PASS | Phase 1 |
| Authorization | PASS | Phase 1 |
| File Processing | PASS | Phase 5 |
| RAG | PASS | Phase 6 |
| User Isolation | PASS | Phase 6 |
| Browser Automation | PASS | Phase 18 |
| Multi-Agent | PASS | Phase 14 |
| Workflow Engine | PASS | Phase 15 |

## Multi-Agent System (Phase 14)

- **Agent Registry**: 11 registered agents with lookup, capability matching, and enable/disable
- **Standard Agent Contract**: BaseAgent abstract class with execute, can_handle, validate_input/output
- **Orchestrator**: Dynamic agent selection, task decomposition, dependency management
- **Research Agent**: Web research with source collection and analysis
- **Coding Agent**: Code generation, execution, debugging, testing
- **Document Agent**: RAG-based document retrieval and grounded answering
- **Verification Agent**: Fact checking, claim verification, consistency checking
- **Task Graph**: DAG with cycle detection, topological sort, dependency management
- **Task Scheduler**: Concurrency control, priority scheduling, timeout detection
- **Parallel Execution**: Independent tasks run concurrently
- **Result Synthesis**: Aggregation with conflict resolution
- **Tool Permissions**: Least-privilege enforcement per agent
- **Prompt Injection Defense**: Agent outputs treated as untrusted data
- **Loop Prevention**: Max steps, visited-state tracking, per-agent limits
- **Cost Controls**: Max LLM calls, max agents, timeouts
- **User Isolation**: All data scoped by user_id
- **Cancellation**: Cooperative cancellation with dependency propagation
- **API**: Full REST API for task management
- **SSE Streaming**: Real-time orchestration events
- **Tests**: 905+ passing tests (825 existing + 80 Phase 14)

## Workflow Engine (Phase 15)

- **DAG-based Execution**: Independent steps run in parallel, dependent steps wait
- **8 Step Types**: AGENT, TOOL, TRANSFORM, CONDITION, PARALLEL, VERIFY, OUTPUT, WAIT
- **DAG Validator**: Cycle detection, missing dependencies, self-dependency, depth limit
- **Template Resolution**: Safe `{{variable}}` resolution with whitelisted prefixes
- **Input/Output Mapping**: Structured data flow between steps
- **Retry Policies**: Per-step configurable retries with exponential backoff
- **Failure Policies**: STOP, RETRY, CONTINUE, SKIP, REPLAN
- **Checkpointing**: State persistence after each step
- **Timeout Enforcement**: Per-step and per-workflow timeouts
- **SSE Streaming**: Real-time execution events
- **Workflow Templates**: Research, Code Development, Document Analysis, Multi-Agent
- **User Isolation**: Every endpoint checks workflow ownership
- **Authentication**: JWT Bearer required on all endpoints
- **API**: 23 endpoints for workflow lifecycle management
- **Frontend**: Workflow builder, execution view, template browser
- **Tests**: 266 passing tests (83 new Phase 15 + 183 existing)

## Advanced Memory & Personalization (Phase 17)

- **8 Memory Types**: Semantic, preference, project, episodic, knowledge, working, procedural, conversational
- **Memory Versioning**: Version tracking with SUPERSEDED status for old versions
- **Duplicate Detection**: Content deduplication via cosine similarity (threshold 0.95)
- **Conflict Resolution**: Automatic superseding of contradictory memories
- **Expiration**: Per-type TTL (conversational=1d, working=3d, episodic=30d)
- **Forgetting**: Forget by topic, project, memory ID, or all
- **Access Frequency Scoring**: Boosts frequently retrieved memories in ranking
- **Audit Logging**: Full trail of create, update, delete, forget, supersede actions
- **Memory Statistics**: Type counts, importance distribution, average version/access
- **Poisoning Protection**: Blocks prompt injection attempts in memory content
- **Secret Detection**: Prevents API keys, passwords, private keys from being stored
- **User Isolation**: All queries enforce user_id filtering
- **Settings**: Automatic memory toggle, max memory tokens, importance thresholds
- **Frontend**: Stats panel, audit log, forget UI, new category tabs
- **API**: 11 endpoints including forget, audit, stats
- **Tests**: 64 passing tests (29 new Phase 17 + 35 existing)

## Controlled Browser Agent (Phase 18)

- **Playwright-based**: Real browser automation with Chromium via Playwright async API
- **Session Management**: Create, list, close sessions scoped by user_id
- **Browser Actions**: Navigate, click, type, select, scroll, back, forward, reload, wait, screenshot, download
- **Page Observation**: Extract text, interactive elements, detect CAPTCHAs
- **SSRF Protection**: Blocks localhost, private IPs, cloud metadata, custom domains
- **Dangerous Scheme Blocking**: Blocks javascript, file, data, vbscript, ftp
- **Prompt Injection Detection**: 8 attack patterns detected in page content
- **LLM Sanitization**: Script tag removal, length limiting before LLM processing
- **Download Security**: Blocks .exe, .bat, .cmd, .ps1, .sh, .msi, .dll, .vbs
- **Sensitive Action Approval**: Submit/purchase/payment/delete actions require explicit user approval
- **CAPTCHA Detection**: Stops at CAPTCHAs — never attempts to bypass
- **User Isolation**: All sessions and actions scoped by user_id
- **Audit Logging**: Full trail of all browser actions per session
- **Database Tables**: browser_sessions, browser_audit_log
- **Skills Integration**: browser-interaction skill with BROWSER category
- **Workflow Integration**: Browser actions available as TOOL steps
- **Agent Integration**: Browser agent registered, action executor routes to BrowserService
- **SSE Streaming**: Goal execution with real-time events
- **Frontend**: Browser page with session management, URL bar, action log, screenshots, approval UI
- **API**: 20 endpoints for session CRUD, browser actions, approvals, goal execution
- **Config**: BROWSER_ENABLED, BROWSER_HEADLESS, timeouts, limits, domain filtering
- **Tests**: 55 passing tests (14 URL validation, 6 download security, 8 prompt injection, 3 sanitization, 5 session state, 2 action model, 8 approval, 2 observer, 7 API integration)
