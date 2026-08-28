# Memory Learning

## Overview

Enhanced memory system with types, importance, confidence, conflict resolution, and expiration.

## Memory Types

- **Episodic**: Past interactions and events
- **Semantic**: Stable facts and knowledge
- **Preference**: User preferences
- **Project**: Project-specific information
- **Task**: Task outcomes and history
- **Workflow**: Workflow execution history
- **Document**: Extracted from documents
- **Temporary**: Short-term context (auto-expires)

## Importance Scoring

Signals: memory type, source (explicit vs inferred), user confirmation, frequency, content keywords.

## Conflict Resolution

When new memory conflicts with existing:
- Explicit user info takes precedence
- Similar content: merge or supersede
- History maintained where appropriate

## Expiration

Temporary memories expire after configurable period (default: 24 hours).
