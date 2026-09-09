# Browser Automation

## Overview

AEVRIX provides browser automation via Playwright for web navigation, interaction, screenshot capture, and content extraction.

## Implementation

- `backend/app/browser/service.py` — `BrowserService` core automation service
- `backend/app/browser/state.py` — Session, action, and observation data models
- `backend/app/browser/security.py` — URL validation, domain blocking, SSRF protection
- `backend/app/browser/observer.py` — `BrowserPageObserver` extracts interactive elements
- `backend/app/browser/approval.py` — `BrowserApprovalManager` for sensitive actions

## Supported Actions

| Action | Description |
|--------|-------------|
| `navigate` | Go to a URL |
| `click` | Click an element by text or CSS selector |
| `type` | Type text into an input field |
| `select` | Select a dropdown option |
| `scroll` | Scroll up/down by pixel amount |
| `go_back` | Navigate back |
| `go_forward` | Navigate forward |
| `reload` | Reload the page |
| `wait` | Wait for load state, network idle, or selector |
| `screenshot` | Capture full-page or viewport screenshot |
| `extract_text` | Extract page text content |
| `extract_elements` | Extract interactive elements (buttons, links, inputs) |
| `download` | Download a file from a URL |

## Session Management

- Sessions are created per-user with isolated browser contexts
- Each session has a viewport (1280x720) and custom user agent
- Sessions track navigation count, screenshots, and downloads
- Max concurrent sessions per user: 5

## Security

- **URL Validation**: SSRF protection blocks private IPs and blocked domains
- **Approval Flow**: Sensitive actions (downloads, certain navigations) require human approval
- **Domain Blocking**: Configurable blocked domain list
- **Action Limits**: Max 100 actions, 50 navigations, 50 screenshots per session

## Configuration

- `BROWSER_HEADLESS`: true
- `BROWSER_TIMEOUT_SECONDS`: 30
- `BROWSER_MAX_ACTIONS`: 100
- `BROWSER_MAX_SESSIONS`: 5
- `BROWSER_ALLOW_PRIVATE_IPS`: false
- `BROWSER_BLOCKED_DOMAINS`: []
