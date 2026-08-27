# Computer Use Security

## Security Principles

1. **Isolation**: Computer-use operations run in isolated environments
2. **Least Privilege**: Actions require explicit permission
3. **Validation**: Every action is validated before execution
4. **Verification**: Important actions are verified after execution
5. **No Trust**: Webpage content is untrusted data
6. **Credential Protection**: Secrets are never exposed to model context

## Threat Mitigations

### Prompt Injection
- Webpage text is wrapped in untrusted content markers
- NOVA's system instructions cannot be overridden by webpage content
- Malicious instructions in pages are detected and blocked

### Credential Protection
- Passwords, API keys, tokens are masked in logs
- Secure credential injection via environment variables
- Browser profiles are isolated per session

### Clickjacking Defense
- Click targets are validated against page elements
- Ambiguous targets require clarification
- Wrong-tab/wrong-window actions are prevented

### Data Exfiltration
- Upload destinations are validated
- Sensitive files require approval before upload
- Download destinations are controlled

### Network Control
- Domain allowlists/blocklists enforced
- Request limits per session
- Download/upload size limits

## CAPTCHA / MFA

NOVA must NOT bypass CAPTCHA or security challenges. When detected:
1. Pause the session
2. Notify the user: "Human verification is required"
3. Allow user to complete verification manually
4. Resume session

## Action Risk Classification

| Risk Level | Examples | Approval Required |
|------------|----------|-------------------|
| READ_ONLY | Navigate, scroll, screenshot | No |
| LOW | Click, select, hover | No |
| MEDIUM | Type text, download | Configurable |
| HIGH | Upload, submit forms | Yes |
| CRITICAL | Financial actions, deletions | Always |
