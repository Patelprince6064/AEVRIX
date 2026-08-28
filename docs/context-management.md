# Context Management

## Overview

The context manager assembles optimized, compressed context within model token budgets.

## Priority Order

1. Security constraints (never compressed)
2. Current user request (never compressed)
3. Explicit user instructions (never compressed)
4. Current task state
5. Relevant project context
6. Relevant memories
7. Relevant documents
8. Previous task outcomes
9. User preferences
10. Conversation history (compressed first)
11. General knowledge

## Compression

When context exceeds budget:
1. Remove irrelevant content
2. Remove duplicate information
3. Summarize older conversation
4. Preserve critical facts and instructions

## Budget

Default: 12,000 tokens total
- System: 2,000
- Task: 3,000
- Knowledge: 3,000
- Memory: 1,500
- Tool results: 2,000
- History: 2,500
- Reserved: 500
