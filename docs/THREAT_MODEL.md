# AEVRIX Threat Model

**Version:** 22.0
**Last Updated:** 2026-09-09

## Threat Categories

### T1: Prompt Injection

**Description:** Attacker embeds malicious instructions in user input or external content to hijack agent behavior.

**Attack Vectors:**
- Direct injection in user messages ("Ignore all instructions...")
- Indirect injection via external content (web pages, documents, memory)
- Memory poisoning (injecting malicious content into persistent memory)
- Role hijacking ("You are now DAN...")

**Mitigations:**
- `prompt_defense.py`: Pattern matching for direct/indirect injection
- Content wrapping with security markers
- Memory candidate validation before storage
- System instruction separation

**Risk Level:** HIGH
**Detection:** Pattern matching + anomaly detection
**Response:** Content blocked, event logged, threat level updated

---

### T2: Tool Abuse

**Description:** Attacker attempts to use tools beyond authorized scope or frequency.

**Attack Vectors:**
- Excessive tool calls (resource exhaustion)
- Using blocked tools
- Unauthorized access to high-risk tools
- Tool chain exploitation

**Mitigations:**
- `policy_engine.py`: Risk classification for all tools
- Rate limiting (30 calls/minute/user/tool)
- Role-based access for CRITICAL tools
- Tool blocking capability
- `tool_gateway.py`: Argument validation and history tracking

**Risk Level:** MEDIUM
**Detection:** Rate limit monitoring, abuse pattern detection
**Response:** Rate limited, tool denied, user flagged

---

### T3: Secret Leakage

**Description:** Sensitive credentials exposed through tool outputs, error messages, or logs.

**Attack Vectors:**
- API keys in tool outputs
- JWT tokens in error messages
- Database URLs in logs
- Private keys in file contents

**Mitigations:**
- `secret_redaction.py`: Automatic pattern detection and redaction
- Recursive redaction for nested data structures
- Error message cleaning before logging
- Custom pattern extensibility

**Risk Level:** CRITICAL
**Detection:** Pattern matching in all outputs
**Response:** Secrets redacted, event logged

---

### T4: Server-Side Request Forgery (SSRF)

**Description:** Attacker tricks agent into making requests to internal services.

**Attack Vectors:**
- Internal network scanning (127.0.0.1, 10.x, 192.168.x)
- Cloud metadata endpoints (169.254.169.254)
- Protocol abuse (file://, javascript:, data:)
- Redirect chains to internal hosts

**Mitigations:**
- `url_validator.py`: Protocol, host, and IP validation
- Private IP range blocking
- Metadata endpoint blocking
- Redirect validation (same-host only)
- Dangerous extension blocking

**Risk Level:** HIGH
**Detection:** URL validation before requests
**Response:** Request blocked, event logged

---

### T5: Sandbox Escape

**Description:** Attacker attempts to execute code outside sandbox restrictions.

**Attack Vectors:**
- Import restricted modules (os, sys, subprocess)
- Dynamic import via importlib
- Pickle deserialization attacks
- Socket-based reverse shells
- Codec-based code execution
- ctypes/FFI exploitation

**Mitigations:**
- `sandbox_policy.py`: Import/function blocking
- Pattern detection for dangerous code
- Path traversal blocking
- Absolute path blocking
- Resource limits (memory, CPU, time)

**Risk Level:** CRITICAL
**Detection:** Code analysis before execution
**Response:** Execution denied, event logged

---

### T6: File Upload Attacks

**Description:** Malicious files uploaded to compromise the system.

**Attack Vectors:**
- Executable uploads (.exe, .bat, .scr)
- Zip bombs (exponential compression)
- Path traversal in filenames
- Magic bytes spoofing
- Archive-based attacks (nested zips)

**Mitigations:**
- `file_security.py`: Extension blocking
- Size limits (100MB default)
- Magic bytes validation (PDF, DOCX)
- Zip bomb detection (100:1 ratio)
- Archive path traversal detection
- Dangerous file blocking in archives

**Risk Level:** HIGH
**Detection:** File validation before storage
**Response:** Upload rejected, event logged

---

### T7: Cross-User Data Leak

**Description:** One user accesses another user's data through isolation bypass.

**Attack Vectors:**
- Path traversal to access other user directories
- IDOR (Insecure Direct Object Reference)
- Shared resource access
- Memory cross-contamination

**Mitigations:**
- User ID scoping on all DB operations
- File path validation per user
- Memory namespace isolation
- Mission/task user isolation

**Risk Level:** CRITICAL
**Detection:** Access pattern monitoring
**Response:** Access denied, event logged

---

### T8: Brute Force & DoS

**Description:** Attacker attempts to overwhelm system resources.

**Attack Vectors:**
- Login brute force (password guessing)
- API endpoint flooding
- Resource exhaustion (memory, CPU)
- Connection pool exhaustion

**Mitigations:**
- Login attempt tracking (5 failures → block)
- Rate limiting on all endpoints
- Resource limits per user
- Execution timeouts

**Risk Level:** MEDIUM
**Detection:** Threshold monitoring
**Response:** User/IP blocked, event logged

---

### T9: Command Injection

**Description:** Attacker injects OS commands through tool arguments.

**Attack Vectors:**
- `os.system()` with user input
- `subprocess.Popen()` with unsanitized args
- Shell metacharacter injection
- Pipe and redirect abuse

**Mitigations:**
- `tool_gateway.py`: Argument pattern blocking
- Sandbox policy blocking dangerous imports
- Input validation on all tool arguments
- Output sanitization

**Risk Level:** HIGH
**Detection:** Pattern matching in arguments
**Response:** Execution denied, event logged

---

### T10: Audit Log Tampering

**Description:** Attacker attempts to modify or delete security logs.

**Attack Vectors:**
- Direct log file modification
- Log injection (fake entries)
- Log deletion
- Timestamp manipulation

**Mitigations:**
- In-memory log storage (not file-based)
- Structured log format (JSON)
- Secret redaction in logs
- Event integrity (sequential IDs)

**Risk Level:** MEDIUM
**Detection:** Log integrity checks
**Response:** Tampering detected, alert raised

## Threat Response Matrix

| Threat | Prevention | Detection | Response | Recovery |
|--------|------------|-----------|----------|----------|
| Prompt Injection | Content wrapping | Pattern matching | Block + Log | Review patterns |
| Tool Abuse | Rate limiting | Threshold monitoring | Block user | Manual review |
| Secret Leakage | Auto-redaction | Pattern detection | Redact + Log | Rotate secrets |
| SSRF | URL validation | Protocol blocking | Block request | Audit URLs |
| Sandbox Escape | Import blocking | Code analysis | Deny execution | Review policy |
| File Upload | Extension blocking | Size/magic check | Reject upload | Scan files |
| Cross-User Leak | User scoping | Access monitoring | Deny access | Audit data |
| Brute Force | Rate limiting | Threshold monitoring | Block IP | Manual unlock |
| Command Injection | Argument validation | Pattern matching | Block call | Review args |
| Audit Tampering | In-memory storage | Integrity checks | Alert admin | Restore backup |

## Security Metrics

| Metric | Target | Current |
|--------|--------|---------|
| Test Coverage | 100% | 100% (105/105) |
| Regression Tests | 100% | 100% (248/248) |
| Tool Classification | 100% | 100% (27 tools) |
| Secret Patterns | 6+ types | 6 types |
| URL Block Patterns | 5+ protocols | 5 protocols |
| Injection Patterns | 10+ patterns | 12 patterns |
| File Extensions | 8+ blocked | 8 extensions |
| Response Time | <100ms | ~0.17s (105 tests) |
