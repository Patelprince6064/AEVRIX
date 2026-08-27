# Computer Use Sessions

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/computer/sessions` | Create a session |
| GET | `/api/computer/sessions` | List sessions |
| GET | `/api/computer/sessions/:id` | Get session details |
| POST | `/api/computer/sessions/:id/start` | Start session |
| POST | `/api/computer/sessions/:id/pause` | Pause session |
| POST | `/api/computer/sessions/:id/resume` | Resume session |
| POST | `/api/computer/sessions/:id/cancel` | Cancel session |
| POST | `/api/computer/sessions/:id/terminate` | Terminate session |
| GET | `/api/computer/sessions/:id/status` | Get session status |
| POST | `/api/computer/sessions/:id/actions` | Execute an action |
| GET | `/api/computer/sessions/:id/actions` | Get action history |
| GET | `/api/computer/sessions/:id/screenshots` | Get screenshots |
| POST | `/api/computer/sessions/:id/execute` | Execute a goal (SSE) |
| GET | `/api/computer/sessions/:id/checkpoint` | Get checkpoint |
| POST | `/api/computer/sessions/:id/checkpoint/restore` | Restore checkpoint |
| GET | `/api/computer/sessions/:id/verification` | Get verification summary |
| GET | `/api/computer/sessions/:id/recovery` | Get recovery history |

## Session Configuration

```json
{
  "allowed_domains": ["github.com"],
  "blocked_domains": ["malicious.com"],
  "requires_approval_for": ["upload", "download"],
  "dry_run": false,
  "task_id": "optional-task-id",
  "workflow_id": "optional-workflow-id"
}
```

## Checkpoint & Recovery

Sessions support checkpoint/restore for long-running workflows:

1. Create checkpoint at any point
2. Store checkpoint externally
3. Restore from checkpoint to resume

## Pause / Resume

Sessions can be paused and resumed:
- Paused sessions preserve state
- Resume re-observes current state
- Continue from last verified action
