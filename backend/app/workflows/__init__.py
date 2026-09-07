"""Phase 15: Workflow Engine & Workflow Orchestration.

Implements:
- Reusable workflow definitions with DAG-based execution
- 8 step types: AGENT, TOOL, TRANSFORM, CONDITION, PARALLEL, VERIFY, OUTPUT, WAIT
- DAG validation with cycle detection
- Parallel execution of independent steps
- Input/output mapping with safe template resolution
- Retry policies with exponential backoff
- Failure policies: STOP, RETRY, CONTINUE, SKIP, REPLAN
- Timeout enforcement per step
- Checkpointing and recovery
- SSE streaming events for real-time monitoring
- Workflow templates (Research, Code, Document, Multi-Agent)
- User isolation and authentication
- Resource limits and cost controls
"""
