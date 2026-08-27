# Computer Use Recovery

## Recovery Strategies

When an action fails, the recovery manager selects an appropriate strategy:

| Error Type | Strategy | Description |
|-----------|----------|-------------|
| Timeout / Network | `retry_with_delay` | Retry after a brief delay |
| Element not found | `re_observe` | Take screenshot, re-identify target |
| Permission denied | `request_approval` | Ask user for permission |
| Stale element | `refresh_page` | Reload and re-observe |
| Tab error | `switch_tab` | Switch to correct tab |
| Unknown | `retry` → `re_observe` → `ask_user` | Escalating strategy |

## Recovery Flow

```
Action fails
 ↓
Error analysis
 ↓
Select strategy
 ↓
Create recovery action
 ↓
Execute recovery
 ↓
Re-attempt original action
 ↓
Max attempts reached?
 ↓ (yes)
Fail safely / ask user
```

## Max Recovery Attempts

Each action gets up to 3 recovery attempts before failing permanently.

## Loop Detection

The system detects repeated actions:
- If the same sequence of actions repeats 2+ times
- The session is stopped
- Recovery is attempted once
- If recovery fails, the user is notified

## Observation Change Detection

After each action, the system compares:
- Previous page state
- Current page state

If expected changes did not occur, the action is marked as potentially unsuccessful.
