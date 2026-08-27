# Computer Use Permissions

## Permission Model

Computer-use permissions control what actions are allowed and what domains can be accessed.

## Configuration

### Domain Permissions

```python
ComputerUsePermissions(
    allowed_domains=["github.com", "vercel.com"],  # Only these domains allowed
    blocked_domains=["malicious.com"],               # These domains blocked
)
```

### Action Permissions

```python
ComputerUsePermissions(
    allowed_actions=["click", "type", "navigate"],   # Only these actions allowed
    denied_actions=["upload"],                        # These actions blocked
)
```

### Approval Requirements

```python
ComputerUsePermissions(
    requires_approval_for=["upload", "download", "submit"],
)
```

### Dry Run

```python
ComputerUsePermissions(dry_run=True)  # Actions validated but not executed
```

## Risk-Based Approval

Actions with HIGH or CRITICAL risk levels always require approval regardless of configuration:

| Risk Level | Default Behavior |
|------------|-----------------|
| READ_ONLY | Auto-approved |
| LOW | Auto-approved |
| MEDIUM | Configurable |
| HIGH | Requires approval |
| CRITICAL | Always requires approval |

## Domain Validation

Before navigating to any URL:
1. Parse the domain from the URL
2. Check against blocked domains
3. Check against allowed domains (if set)
4. Block or request approval based on policy
