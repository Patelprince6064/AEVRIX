# Browser Automation

## Overview

NOVA's browser automation provides controlled web navigation, page observation, and UI interaction through the computer-use module.

## Supported Actions

| Action | Description | Risk |
|--------|-------------|------|
| `navigate` | Open a URL | READ_ONLY |
| `click` | Click a UI element | LOW |
| `type` | Type text into a field | MEDIUM |
| `scroll` | Scroll the page | READ_ONLY |
| `hover` | Hover over an element | READ_ONLY |
| `select` | Select a dropdown option | LOW |
| `check` / `uncheck` | Toggle checkboxes | LOW |
| `press_key` | Press a keyboard key | LOW |
| `new_tab` | Open a new browser tab | READ_ONLY |
| `switch_tab` | Switch to a different tab | READ_ONLY |
| `close_tab` | Close a browser tab | LOW |
| `go_back` | Navigate back | READ_ONLY |
| `go_forward` | Navigate forward | READ_ONLY |
| `reload` | Reload the page | READ_ONLY |
| `upload` | Upload a file | HIGH |
| `download` | Download a file | MEDIUM |
| `screenshot` | Capture a screenshot | READ_ONLY |
| `wait` | Wait for a duration | READ_ONLY |

## Safety Features

- **Click safety**: Validates target exists and matches intended element
- **Type safety**: Masks sensitive data in logs and action history
- **Navigation safety**: Checks domain allowlists before navigation
- **Tab safety**: Verifies correct tab before performing actions
- **Form safety**: Validates form fields before submission

## Multi-Tab Management

- Track tab_id, url, title, active status
- Prevent operating on wrong tabs
- Limit maximum concurrent tabs (default: 10)

## Domain Control

Configure allowed/blocked domains per session:

```json
{
  "allowed_domains": ["github.com", "vercel.com"],
  "blocked_domains": ["malicious.com"]
}
```
