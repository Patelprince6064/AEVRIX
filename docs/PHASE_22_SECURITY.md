# Phase 22: Advanced Security & Sandboxing

**Status:** COMPLETE ✅
**Tests:** 105/105 passing
**Regression:** 248/248 existing tests passing

## Overview

Phase 22 implements comprehensive security controls across the AEVRIX platform, providing defense-in-depth against prompt injection, tool abuse, secret leakage, SSRF attacks, sandbox escapes, and cross-user data leaks.

## Security Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    SECURITY LAYER                        │
├─────────────────────────────────────────────────────────┤
│  Policy Engine → Tool Gateway → Sandbox → Execution      │
│       ↓              ↓            ↓                     │
│  Risk Classification  Argument   Code Validation         │
│  Role-based Access    Validation Pattern Detection       │
│  Rate Limiting        History    Resource Limits          │
├─────────────────────────────────────────────────────────┤
│  Secret Redaction │ URL Validator │ Prompt Defense       │
├─────────────────────────────────────────────────────────┤
│  Audit Logger │ Security Monitor │ File Security         │
└─────────────────────────────────────────────────────────┘
```

## Components

### 1. Action Policy Engine (`policy_engine.py`)
Centralized authorization for every tool call before execution.

- **Risk Classification**: LOW / MEDIUM / HIGH / CRITICAL for all tools
- **Decision Types**: ALLOW / DENY / REQUIRE_APPROVAL / SANDBOX_REQUIRED / RATE_LIMITED
- **Rate Limiting**: 30 calls per minute per user per tool
- **Role-based Access**: CRITICAL tools require admin role

| Tool | Risk | Sandbox | Approval |
|------|------|---------|----------|
| calculator | LOW | No | No |
| web_search | MEDIUM | No | No |
| python_execute | HIGH | Yes | No |
| file_delete | HIGH | No | Yes |
| financial_transaction | CRITICAL | No | Yes |

### 2. Tool Security Gateway (`tool_gateway.py`)
Validates tool arguments and blocks dangerous patterns.

- **Argument Validation**: Blocks `os.system`, `subprocess`, `eval`, path traversal
- **URL Validation**: Blocks `javascript:` and `data:` URLs
- **Execution History**: Tracks all tool calls per user

### 3. Sandbox Policy (`sandbox_policy.py`)
Code validation for sandboxed execution (python_execute, python_analyze).

- **Blocked Imports**: os, sys, subprocess, socket, importlib, ctypes, etc.
- **Blocked Functions**: eval, exec, compile, __import__, getattr with dangerous args
- **Path Traversal Detection**: Blocks `../` patterns
- **Absolute Path Blocking**: Prevents access to system directories
- **Predefined Policies**: DEFAULT, HIGH_SECURITY, UNTRUSTED

### 4. Secret Redaction (`secret_redaction.py`)
Automatic detection and redaction of secrets in all outputs.

- **Patterns Detected**: API keys, JWTs, AWS keys, database URLs, private keys
- **Recursive Redaction**: Works on dicts, lists, strings
- **Error Message Cleaning**: Strips secrets from error messages before logging
- **Custom Patterns**: Extensible regex pattern system

### 5. URL Security Validator (`url_validator.py`)
SSRF protection and URL validation.

- **Protocol Blocking**: javascript:, data:, file:, ftp: schemes
- **Host Blocking**: localhost, 127.0.0.1, 0.0.0.0, metadata endpoints
- **Private IP Blocking**: 10.x, 172.16-31.x, 192.168.x ranges
- **Redirect Validation**: Blocks cross-domain redirects
- **Extension Validation**: Blocks dangerous file extensions
- **Domain Blocking**: Configurable blocked domain list

### 6. Prompt Injection Defense (`prompt_defense.py`)
Detection and prevention of prompt injection attacks.

- **Direct Injection**: Detects "ignore instructions", "you are now", role hijacking
- **Indirect Injection**: Detects embedded instructions in external content
- **Content Wrapping**: Wraps untrusted content with security markers
- **Memory Poisoning**: Validates memory candidates for injection patterns
- **System Instructions**: Separates system prompts from user content

### 7. Security Audit Logger (`audit.py`)
Comprehensive event logging for security analysis.

- **Event Types**: Login, tool execution, security violations, access denied
- **Severity Levels**: INFO, WARNING, ERROR, CRITICAL
- **User Isolation**: Events scoped per user
- **Secret-free Logs**: All secrets automatically redacted

### 8. Security Monitor (`monitoring.py`)
Real-time threat detection and response.

- **Brute Force Detection**: Flags users with 5+ failed logins in 5 minutes
- **Tool Abuse Detection**: Flags users with 10+ denials in 5 minutes
- **Injection Detection**: Tracks suspicious prompt patterns
- **Threat Level Assessment**: NONE / LOW / MEDIUM / HIGH / CRITICAL
- **User/IP Blocking**: Manual and automatic blocking capabilities

### 9. File Security Validator (`file_security.py`)
File upload/download and archive security.

- **Extension Blocking**: .exe, .bat, .cmd, .scr, .com, .pif, .msi, .dll
- **Size Limits**: 100MB default, configurable per policy
- **Path Traversal Detection**: Blocks `../` in filenames
- **Magic Bytes Validation**: Validates PDF (25 50 44 46), DOCX (50 4B 03 04)
- **Zip Bomb Detection**: Blocks archives > 100:1 compression ratio
- **Archive Path Traversal**: Detects `../` in zip entry names
- **Dangerous File Blocking**: Blocks .exe, .bat, .ps1 in archives

## Integration Points

### Existing Systems (Pre-Phase 22)
- **Auth**: JWT validation, user isolation (Phase 2)
- **Sandbox**: Code execution with resource limits (Phase 10)
- **Browser**: URL validation, navigation security (Phase 10)
- **Tools**: 27+ tools with existing safety checks (Phase 10)
- **Memory**: User-scoped memory isolation (Phase 7)
- **Mission Engine**: Mission-level user isolation (Phase 21)

### Phase 22 Additions
- All tool calls pass through Policy Engine before execution
- Secret redaction applied to all tool outputs and error messages
- Audit logging for all security-relevant events
- Threat monitoring with automatic blocking

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/security/audit/events` | GET | List audit events |
| `/api/v1/security/audit/summary` | GET | Get security summary |
| `/api/v1/security/monitor/status` | GET | Get threat status |
| `/api/v1/security/monitor/block` | POST | Block user/IP |

## Configuration

All Phase 22 settings in `backend/app/core/config.py`:

```python
# Security defaults
TOOL_APPROVAL_REQUIRED: bool = True
SANDBOX_SECURITY_LEVEL: str = "high"
SECRET_REDACTION_ENABLED: bool = True
AUDIT_LOGGING_ENABLED: bool = True
SSRF_PROTECTION_ENABLED: bool = True
PROMPT_INJECTION_DEFENSE: bool = True
```

## Test Coverage

105 tests across 15 test classes:

| Class | Tests | Coverage |
|-------|-------|----------|
| TestPolicyEngine | 7 | Risk classification, authorization, rate limiting |
| TestToolGateway | 5 | Argument validation, blocking, history |
| TestSecretRedaction | 9 | Pattern detection, recursive redaction |
| TestURLValidation | 14 | SSRF, protocol, host, redirect blocking |
| TestPromptInjectionDefense | 11 | Direct/indirect injection, memory poisoning |
| TestAuditLogger | 10 | Event logging, secret-free logs |
| TestSecurityMonitor | 10 | Brute force, abuse, threat levels |
| TestSandboxPolicy | 9 | Code validation, blocked patterns |
| TestFileSecurity | 12 | Upload, archive, magic bytes |
| TestCrossUserIsolation | 2 | User data isolation |
| TestConfigSecurity | 2 | Security config defaults |
| TestCommandInjectionDefense | 3 | rm -rf, subprocess, eval blocking |
| TestSecretLeakage | 3 | No secrets in errors/output/logs |
| TestSandboxEscape | 5 | importlib, pickle, socket, codecs |
| TestIntegrationSecurity | 4 | Full pipeline, cross-component |

## Files

```
backend/app/security/
├── __init__.py          # Module exports
├── policy_engine.py     # Centralized action policy engine
├── tool_gateway.py      # Tool security gateway
├── secret_redaction.py  # Secret detection and redaction
├── url_validator.py     # SSRF protection
├── prompt_defense.py    # Prompt injection defense
├── audit.py             # Security audit logging
├── monitoring.py        # Threat monitoring
├── sandbox_policy.py    # Sandbox policy validation
└── file_security.py     # File upload/archive security
```
