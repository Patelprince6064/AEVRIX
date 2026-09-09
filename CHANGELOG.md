# Changelog

## v1.0.0 (2026-09-10)

AEVRIX initial production release.

### Core Agent System
- Chat with context awareness
- Persistent memory (episodic, semantic, procedural)
- Planning and replanning
- Tool calling (web search, Python execution, file operations)
- Verification and quality scoring
- Error recovery and adaptive planning

### RAG & Intelligence
- Document upload and processing (PDF, DOCX, CSV, XLSX, TXT)
- Text chunking and embedding generation
- Semantic vector retrieval
- Hybrid search (keyword + semantic)
- User-isolated document storage

### Multi-Agent Orchestration
- Task decomposition and graph planning
- Agent delegation and routing
- Concurrent execution with async orchestration
- Result aggregation and synthesis
- Approval workflows

### Workflows
- DAG-based workflow definition
- Step execution with dependency resolution
- Trigger system (manual, scheduled, event-based)
- Condition evaluation
- Execution history and recovery

### Skills
- Skill definition and marketplace
- Skill discovery and validation
- Skill execution with streaming
- Built-in system skills

### Browser Automation
- Playwright-based browser sessions
- Navigate, click, type, scroll actions
- Screenshot capture
- Approval-based execution
- Session management

### Artifact Generation
- PDF, DOCX, XLSX, PPTX generation
- Template system
- Validation and verification
- Secure storage with user isolation

### Scheduler & Missions
- One-time, recurring, interval, and delayed task scheduling
- Condition watch triggers
- Long-running mission execution
- Checkpoint and recovery
- Adaptive replanning

### Security
- JWT authentication with refresh
- Google OAuth integration
- Role-based access control
- User isolation across all resources
- Tool gateway with action policies
- Sandbox execution
- SSRF, prompt injection, path traversal protection
- Secret redaction in logs
- Audit logging

### Production
- Health checks (live, ready, deep)
- Worker recovery and job retry
- Queue management with locking
- Backpressure control
- Graceful shutdown
- SQLite WAL mode for reliability
