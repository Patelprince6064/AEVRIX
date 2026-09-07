# Phase 18: Controlled Browser Agent & Web Interaction

**Date**: September 7, 2026  
**Status**: Complete ✅  
**Tests**: 55/55 passing (54 browser + 1 skill registration)

## Overview

Phase 18 adds a controlled browser automation system to the AEVRIX agent, enabling autonomous web browsing with security controls, user approval workflows, session management, and full integration with existing Skills, Workflows, Agents, Memory, and RAG systems.

## Architecture

### Browser Module (`backend/app/browser/`)

| Component | File | Purpose |
|-----------|------|---------|
| **State Models** | `state.py` | BrowserSession, BrowserAction, BrowserObservation, enums |
| **Security** | `security.py` | URL validation, SSRF blocking, prompt injection detection, LLM sanitization |
| **Observer** | `observer.py` | Playwright page inspection (text, elements, CAPTCHA detection) |
| **Approval** | `approval.py` | Sensitive action approval manager (submit, purchase, payment, delete) |
| **Service** | `service.py` | Playwright singleton wrapper with session management |

### Key Design Decisions

- **Playwright-based**: Real browser automation via Playwright async API with Chromium
- **Singleton BrowserService**: One browser instance, multiple contexts per session
- **Session isolation**: Every session scoped by `user_id` — users cannot access other users' sessions
- **Untrusted content**: All webpage content treated as untrusted — never followed as instructions
- **SSRF protection**: Localhost, private IPs, cloud metadata endpoints blocked
- **Dangerous scheme blocking**: `file:`, `javascript:`, `data:`, `vbscript:` blocked
- **Approval workflow**: Sensitive actions (purchase, payment, send, delete, etc.) require explicit user approval
- **CAPTCHA detection**: Browser stops at CAPTCHAs — never attempts to bypass

## Security Controls

### URL Validation
- Blocks localhost, 127.0.0.1, private IP ranges (10.x, 172.16-31.x, 192.168.x)
- Blocks cloud metadata endpoints (169.254.169.254)
- Blocks custom configured domains
- Blocks dangerous schemes: `javascript:`, `file:`, `data:`, `vbscript:`, `ftp:`

### Prompt Injection Defense
- Detects common injection patterns: "ignore instructions", "override system prompt", "disregard rules"
- Detects credential exfiltration attempts: "send to", "email to", "POST to"
- Detects system prompt revelation attempts
- Sanitizes content before sending to LLM (removes `<script>` tags, limits length)

### Download Security
- Blocks dangerous file extensions: `.exe`, `.bat`, `.cmd`, `.ps1`, `.sh`, `.msi`, `.dll`, `.vbs`
- Allows safe extensions: `.pdf`, `.docx`, `.csv`, `.json`, `.txt`, `.zip`, `.png`, `.jpg`

### Sensitive Action Approval
Click actions on elements matching these patterns require approval:
- `input[type="submit"]`, `button[type="submit"]`
- Keywords: "purchase", "buy", "checkout", "pay", "confirm order", "send", "delete", "remove", "submit"

Type actions on fields matching these patterns require approval:
- `input[type="password"]`, `input[type="email"]`, fields with "password", "credit card", "cvv" in name/id/placeholder

Navigation to URLs containing "checkout", "payment", "purchase", "cart" requires approval.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/browser/sessions` | Create new browser session |
| GET | `/api/browser/sessions` | List user's browser sessions |
| GET | `/api/browser/sessions/{id}` | Get session details |
| DELETE | `/api/browser/sessions/{id}` | Close and delete session |
| POST | `/api/browser/sessions/{id}/navigate` | Navigate to URL |
| POST | `/api/browser/sessions/{id}/click` | Click element by selector |
| POST | `/api/browser/sessions/{id}/type` | Type text into input |
| POST | `/api/browser/sessions/{id}/select` | Select dropdown option |
| POST | `/api/browser/sessions/{id}/scroll` | Scroll page |
| POST | `/api/browser/sessions/{id}/back` | Go back |
| POST | `/api/browser/sessions/{id}/forward` | Go forward |
| POST | `/api/browser/sessions/{id}/reload` | Reload page |
| POST | `/api/browser/sessions/{id}/wait` | Wait for selector/timeout |
| POST | `/api/browser/sessions/{id}/screenshot` | Take screenshot |
| POST | `/api/browser/sessions/{id}/download` | Download file |
| POST | `/api/browser/sessions/{id}/observe` | Observe page content |
| POST | `/api/browser/sessions/{id}/action` | Execute generic browser action |
| GET | `/api/browser/sessions/{id}/approvals` | Get pending approval requests |
| POST | `/api/browser/sessions/{id}/approvals/{req_id}/approve` | Approve request |
| POST | `/api/browser/sessions/{id}/approvals/{req_id}/reject` | Reject request |
| POST | `/api/browser/sessions/{id}/execute-goal` | Execute goal via SSE streaming |

## Integration Points

### Skills Integration
- `browser-interaction` skill added to `SkillCategory.BROWSER`
- Required tools: `browser_navigate`, `browser_click`, `browser_type`, `browser_scroll`
- Required agents: `browser`

### Workflow Integration
- Browser actions can be used as TOOL steps in workflows
- Action executor updated to route browser commands to BrowserService
- Browser sessions can be created/resumed within workflow contexts

### Agent Integration
- Browser agent registered in agent registry
- Computer use action executor routes to BrowserService when `browser_session_id` is set
- Fallback to stub actions when no browser session

### Memory Integration
- Browser observations can be stored as episodic memories
- Navigation history tracked per session

### Frontend
- **BrowserPage**: Full page with session list, URL bar, action log, screenshots
- **BrowserPanel**: Session info, action buttons, screenshot viewer
- **BrowserSessionList**: Session sidebar with status indicators
- **BrowserActionLog**: Activity log with timestamps
- **ApprovalRequest**: Approval UI with approve/reject buttons
- Sidebar navigation button (globe icon) added

## Configuration

```python
BROWSER_ENABLED = True
BROWSER_HEADLESS = True
BROWSER_TIMEOUT_MS = 30000
BROWSER_NAVIGATION_TIMEOUT_MS = 30000
BROWSER_ACTION_TIMEOUT_MS = 10000
BROWSER_MAX_SESSIONS_PER_USER = 5
BROWSER_MAX_PAGES_PER_SESSION = 10
BROWSER_ALLOWED_DOMAINS = []
BROWSER_BLOCKED_DOMAINS = ["localhost", "127.0.0.1", "169.254.169.254"]
BROWSER_SCREENSHOT_DIR = "screenshots"
BROWSER_DOWNLOAD_DIR = "downloads"
```

## Database Tables

- `browser_sessions`: Session storage with user_id, status, page count, navigation/screenshot counters
- `browser_audit_log`: Full audit trail of all browser actions per session

## Files Created/Modified

### New Files
- `backend/app/browser/__init__.py`
- `backend/app/browser/state.py`
- `backend/app/browser/security.py`
- `backend/app/browser/observer.py`
- `backend/app/browser/approval.py`
- `backend/app/browser/service.py`
- `backend/app/schemas/browser.py`
- `backend/app/api/routes/browser.py`
- `frontend/src/services/browserApi.js`
- `frontend/src/pages/BrowserPage.jsx`
- `frontend/src/components/Browser/BrowserPanel.jsx`
- `frontend/src/components/Browser/BrowserSessionList.jsx`
- `frontend/src/components/Browser/BrowserActionLog.jsx`
- `frontend/src/components/Browser/ApprovalRequest.jsx`
- `tests/browser/test_phase18.py`

### Modified Files
- `backend/app/api/routes/__init__.py` — registered browser router
- `backend/app/computer_use/action_executor.py` — real browser integration
- `backend/app/skills/definition.py` — added `BROWSER` category
- `backend/app/skills/builtin/skills.py` — added browser-interaction skill
- `backend/app/db/models.py` — added browser tables
- `backend/app/core/config.py` — added Phase 18 config
- `backend/requirements.txt` — added playwright
- `frontend/src/App.jsx` — browser page routing
- `frontend/src/pages/ChatPage.jsx` — onNavigateBrowser prop
- `frontend/src/components/Sidebar/Sidebar.jsx` — browser nav button
