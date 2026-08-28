# Knowledge Graph

## Overview

Optional graph-based knowledge for relational queries.

## Entity Types

- User, Project, Document, Task, Workflow, Agent, Tool, Concept, Technology, Decision, File

## Relationship Types

- owns, contains, uses, produced, references, affects, depends_on, implements, related_to, created_by

## Usage

Graph retrieval combines with vector RAG for comprehensive answers:

```
"What technologies does my project use?"
→ Graph: Project → USES → Technology
→ Vector: semantic search for technology references
→ Merge results
```

## Configuration

```python
ENABLE_KNOWLEDGE_GRAPH = True
MAX_GRAPH_DEPTH = 4
```
