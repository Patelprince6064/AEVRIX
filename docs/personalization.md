# Personalization

## Overview

Adapts response format, detail, and style to user preferences.

## Response Styles

- concise, detailed, balanced, code_first, explanation_first, bullet_based, step_by_step

## Preference Learning

- Explicit: User directly states preference
- Implicit: Inferred from repeated patterns
- Negative: "Don't use X" / "Avoid Y"

## Priority

Current explicit instructions always override learned preferences.

## Configuration

```python
ENABLE_PERSONALIZATION = True
```
