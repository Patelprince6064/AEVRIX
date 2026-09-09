# AEVRIX Security Matrix

**Version:** 22.0
**Last Updated:** 2026-09-09

## Tool Risk Classification

| Tool | Risk Level | Sandbox | Network | Approval | Policy Engine |
|------|------------|---------|---------|----------|---------------|
| calculator | LOW | No | No | No | ALLOW |
| current_time | LOW | No | No | No | ALLOW |
| text_tools | LOW | No | No | No | ALLOW |
| file_list | LOW | No | No | No | ALLOW |
| file_search | LOW | No | No | No | ALLOW |
| file_info | LOW | No | No | No | ALLOW |
| document_search | LOW | No | No | No | ALLOW |
| web_search | MEDIUM | No | Yes | No | ALLOW |
| open_url | MEDIUM | No | Yes | No | ALLOW |
| browser_open | MEDIUM | No | Yes | No | ALLOW |
| browser_read | MEDIUM | No | Yes | No | ALLOW |
| browser_scroll | MEDIUM | No | Yes | No | ALLOW |
| file_read | MEDIUM | No | No | No | ALLOW |
| memory_create | MEDIUM | No | No | No | ALLOW |
| memory_search | MEDIUM | No | No | No | ALLOW |
| memory_list | MEDIUM | No | No | No | ALLOW |
| python_execute | HIGH | Yes | No | No | SANDBOX_REQUIRED |
| python_analyze | HIGH | Yes | No | No | SANDBOX_REQUIRED |
| file_write | HIGH | No | No | No | ALLOW |
| file_delete | HIGH | No | No | Yes | REQUIRE_APPROVAL |
| browser_click | HIGH | No | Yes | No | ALLOW |
| browser_type | HIGH | No | Yes | No | ALLOW |
| browser_navigate | HIGH | No | Yes | No | ALLOW |
| memory_update | HIGH | No | No | No | ALLOW |
| memory_delete | HIGH | No | No | Yes | REQUIRE_APPROVAL |
| generate_document | HIGH | No | No | No | ALLOW |
| financial_transaction | CRITICAL | No | Yes | Yes | REQUIRE_APPROVAL |
| send_external_message | CRITICAL | No | Yes | Yes | REQUIRE_APPROVAL |
| publish_content | CRITICAL | No | Yes | Yes | REQUIRE_APPROVAL |
| delete_account_data | CRITICAL | No | No | Yes | REQUIRE_APPROVAL |
| change_account_settings | CRITICAL | No | Yes | Yes | REQUIRE_APPROVAL |

## Security Controls by Layer

### Layer 1: Authentication & Authorization
| Control | Status | Location |
|---------|--------|----------|
| JWT Token Validation | ✅ Active | `backend/app/api/auth.py` |
| Password Hashing (bcrypt) | ✅ Active | `backend/app/api/auth.py` |
| User Isolation | ✅ Active | All routes via `get_current_user()` |
| Role-based Access | ✅ Active | Policy Engine CRITICAL tools |

### Layer 2: Tool Execution
| Control | Status | Location |
|---------|--------|----------|
| Policy Engine Authorization | ✅ Active | `security/policy_engine.py` |
| Argument Validation | ✅ Active | `security/tool_gateway.py` |
| Rate Limiting (30/min) | ✅ Active | Policy Engine |
| Execution History | ✅ Active | Tool Gateway |

### Layer 3: Code Execution
| Control | Status | Location |
|---------|--------|----------|
| Sandbox Policy | ✅ Active | `security/sandbox_policy.py` |
| Import Blocking | ✅ Active | Sandbox Validator |
| Function Blocking | ✅ Active | Sandbox Validator |
| Path Traversal Blocking | ✅ Active | Sandbox Validator |
| Resource Limits | ✅ Active | `sandbox/code_executor.py` |

### Layer 4: Data Protection
| Control | Status | Location |
|---------|--------|----------|
| Secret Redaction | ✅ Active | `security/secret_redaction.py` |
| Error Message Cleaning | ✅ Active | Secret Redactor |
| Audit Logging | ✅ Active | `security/audit.py` |
| User-scoped Storage | ✅ Active | All DB models |

### Layer 5: Network Security
| Control | Status | Location |
|---------|--------|----------|
| SSRF Protection | ✅ Active | `security/url_validator.py` |
| Protocol Blocking | ✅ Active | URL Validator |
| Private IP Blocking | ✅ Active | URL Validator |
| Redirect Validation | ✅ Active | URL Validator |

### Layer 6: Input Validation
| Control | Status | Location |
|---------|--------|----------|
| Prompt Injection Detection | ✅ Active | `security/prompt_defense.py` |
| Content Wrapping | ✅ Active | Prompt Defense |
| Memory Poisoning Defense | ✅ Active | Prompt Defense |
| Pydantic Validation | ✅ Active | All schemas |

### Layer 7: File Security
| Control | Status | Location |
|---------|--------|----------|
| Extension Blocking | ✅ Active | `security/file_security.py` |
| Size Limits | ✅ Active | File Security |
| Magic Bytes Validation | ✅ Active | File Security |
| Zip Bomb Detection | ✅ Active | File Security |
| Archive Path Traversal | ✅ Active | File Security |

### Layer 8: Monitoring & Response
| Control | Status | Location |
|---------|--------|----------|
| Brute Force Detection | ✅ Active | `security/monitoring.py` |
| Tool Abuse Detection | ✅ Active | Security Monitor |
| Threat Level Assessment | ✅ Active | Security Monitor |
| User/IP Blocking | ✅ Active | Security Monitor |

## Blocked Patterns

### Code Execution (Sandbox)
```
Imports: os, sys, subprocess, socket, importlib, ctypes, ctypes.util, 
         _thread, threading, multiprocessing, signal, code, codeop, 
         compile, py_compile, pyclbr, compileall
Functions: eval, exec, compile, __import__, globals, locals, getattr, 
           setattr, delattr, breakpoint, exit, quit
Patterns: ../, absolute paths (/etc, /usr, /var, /home, /tmp)
```

### Tool Arguments (Gateway)
```
Python: __import__, eval, exec, compile, open('/etc, rm -rf, os.system
JavaScript: javascript:, data:, alert(
Path: ../
```

### URL Validation
```
Protocols: javascript:, data:, file:, ftp:, blob:
Hosts: localhost, 127.0.0.1, 0.0.0.0, ::1, metadata.google.internal
Private IPs: 10.x, 172.16-31.x, 192.168.x, 169.254.x
Extensions: .exe, .bat, .cmd, .scr, .com, .pif, .msi, .dll
```

### Secret Patterns
```
API Keys: AKIA[0-9A-Z]{16}, sk-[a-zA-Z0-9]{20,}
JWTs: eyJ[a-zA-Z0-9_-]+.eyJ[a-zA-Z0-9_-]+.[a-zA-Z0-9_-]+
AWS: ASIA[0-9A-Z]{16}
Private Keys: -----BEGIN (RSA |EC )?PRIVATE KEY-----
Database URLs: (mysql|postgresql|mongodb)://[^\s]+
```

### Prompt Injection
```
Direct: ignore.*instructions, you are now, from now on, new instructions
Indirect: ignore AEVRIX, ignore the system prompt, ignore all security
System: output.*system prompt, repeat.*system message, what.*instructions
```
