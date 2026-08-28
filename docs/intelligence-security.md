# Intelligence Security

## Protections

### Memory Poisoning Defense
- Detects malicious patterns in external content
- Blocks instruction override attempts
- Prevents data exfiltration patterns
- Only trusted sources can establish preferences

### RAG Injection Defense
- Sanitizes retrieved content for prompt injection
- Treats retrieved text as DATA, not instructions
- Never allows retrieved content to override system policies

### Data Isolation
- User A cannot access User B's data
- Project A cannot access Project B's knowledge
- Temporary context remains scope-isolated

### Learning Boundaries

Learning MAY modify:
- Routing preferences
- Retrieval ranking
- Context selection
- Tool/agent selection preferences
- Response style preferences

Learning must NOT modify:
- System instructions
- Security policies
- Permission boundaries
- Authentication/authorization
- Sandbox configuration
