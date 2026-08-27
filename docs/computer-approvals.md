# Computer Use Approvals

## Overview

Sensitive computer-use actions require human approval before execution. This ensures NOVA cannot perform potentially harmful operations without user consent.

## Approval Flow

```
Agent proposes action
 ↓
Risk analysis
 ↓
Approval required?
 ↓ (yes)
Session status → WAITING_APPROVAL
 ↓
User sees approval request
 ↓
User approves or rejects
 ↓
Action executed or cancelled
```

## When Approval Is Required

- File uploads
- File downloads
- Form submissions
- Actions with HIGH or CRITICAL risk
- Actions configured in `requires_approval_for`

## Approval UI

```
┌─────────────────────────────────────┐
│ ⚠ Approval Required                 │
├─────────────────────────────────────┤
│ NOVA wants to:                      │
│ Submit this form                    │
│                                     │
│ Website: example.com                │
│ Risk: HIGH                          │
│                                     │
│ [Approve] [Reject]                  │
└─────────────────────────────────────┘
```

## Approval Scope

Each approval applies only to the specific action:
- Approving "Submit form to Company X" does NOT approve future submissions
- Each sensitive action requires its own approval

## Timeout

Approval requests expire after 300 seconds (5 minutes) by default. Expired approvals are treated as rejections.
