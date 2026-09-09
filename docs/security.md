# Security Architecture

## Overview

AEVRIX implements defense-in-depth security across authentication, tool execution, code sandboxing, input validation, and audit logging.

## Security Layers

### 1. Authentication & Authorization

- JWT tokens with session tracking and revocation
- API key authentication with scoped permissions
- Google OAuth with account linking
- Role-based access control (user, admin, super_admin)
- All data scoped by `user_id`

### 2. Rate Limiting & Backpressure

- Per-IP rate limiting with endpoint-specific limits
- Backpressure system rejects requests when system is overloaded
- HTTP 429 (rate limited) and 503 (overloaded) responses with Retry-After headers

### 3. Tool Gateway

`backend/app/security/tool_gateway.py`:
- All tool invocations pass through the gateway
- Policy engine assesses risk level per tool/action
- Input validation against schemas
- Secret redaction in logs and outputs
- Full audit trail of every invocation

### 4. Code Sandboxing

`backend/app/security/sandbox_policy.py`:
- Network access control (deny/allowlist/allow_all)
- Filesystem isolation (read_only/isolated/restricted)
- CPU, memory, and timeout limits
- Python module allowlist/blocklist
- Builtin function blocklist (eval, exec, compile, __import__)
- Dangerous pattern detection (os.system, subprocess, path traversal)

### 5. Prompt Injection Defense

`backend/app/security/prompt_defense.py`:
- 20+ direct injection patterns detected and neutralized
- Indirect injection patterns for external content
- Agent outputs sanitized before use as context
- Severity scoring (low/medium/high/critical)

### 6. URL Validation

`backend/app/security/url_validator.py`:
- SSRF protection blocks private IPs and localhost
- Domain allowlist/blocklist
- Protocol validation (https preferred)
- Download URL validation

### 7. Secret Redaction

`backend/app/security/secret_redaction.py`:
- API keys, tokens, passwords redacted from logs
- Pattern-based detection for common secret formats
- Applied to all tool outputs and error messages

### 8. File Security

`backend/app/security/file_security.py`:
- File type validation
- Archive extraction limits (max files, max size)
- Upload content scanning

### 9. Audit Logging

`backend/app/security/audit.py`:
- All security-relevant events logged
- Login attempts, tool invocations, policy decisions
- Configurable retention (default 90 days)

### 10. Security Monitoring

`backend/app/security/monitoring.py`:
- Real-time security event monitoring
- Anomaly detection for suspicious patterns
- Alert thresholds for brute force and injection attempts

## Security Headers

Applied to all HTTP responses:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `Strict-Transport-Security: max-age=31536000; includeSubDomains`

## Configuration

Key security settings:
- `SECURITY_ENABLED`: true
- `TOOL_GATEWAY_ENABLED`: true
- `SECRET_REDACTION_ENABLED`: true
- `SSRF_PROTECTION_ENABLED`: true
- `PROMPT_INJECTION_DEFENSE_ENABLED`: true
- `MAX_LOGIN_ATTEMPTS`: 10
- `LOGIN_LOCKOUT_DURATION`: 900s
- `MIN_PASSWORD_LENGTH`: 8
