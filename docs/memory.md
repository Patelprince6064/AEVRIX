# Persistent Memory

## Overview

AEVRIX provides a persistent memory system that stores, retrieves, and manages memories across conversations. Memories are vector-indexed for semantic search and support multiple types, importance levels, and expiration policies.

## Implementation

- `backend/app/memory/service.py` — `MemoryService` orchestrating all memory operations
- `backend/app/memory/extractor.py` — Automatic memory extraction from conversation turns
- `backend/app/memory/retriever.py` — `HybridRetriever` combining vector and keyword search
- `backend/app/memory/knowledge.py` — `KnowledgeIndexer` for document chunk retrieval
- `backend/app/memory/policies.py` — `MemoryPolicy` for creation validation
- `backend/app/memory/factory.py` — Creates embedding provider and vector store
- `backend/app/memory/sqlite_vector_store.py` — SQLite-based vector store
- `backend/app/memory/pgvector_store.py` — PostgreSQL pgvector-based vector store
- `backend/app/memory/summarizer.py` — Conversation summarization

## Memory Types

| Type | Expiration | Description |
|------|-----------|-------------|
| `semantic` | Permanent | Factual knowledge |
| `episodic` | 90 days | Event-based memories |
| `working` | 7 days | Short-term working memory |
| `preference` | Permanent | User preferences |
| `project` | 180 days | Project-specific knowledge |
| `knowledge` | 180 days | Domain knowledge |
| `procedural` | Permanent | How-to knowledge |
| `conversational` | 1 day | Conversation-derived memories |

## Key Features

- **Duplicate Detection**: Content similarity check (>85% overlap) prevents duplicates
- **Conflict Resolution**: Detects preference changes and supersedes old memories
- **Vector Embeddings**: Uses FastEmbed (`BAAI/bge-small-en-v1.5`, 384 dimensions) by default
- **Hybrid Retrieval**: Combines semantic vector search with keyword matching
- **User Isolation**: All memories scoped by `user_id`
- **Audit Logging**: Every create/read/update/delete/search is logged
- **Forget Operations**: Forget by ID, topic, project, or all

## Context Assembly

`retrieve_for_context()` fetches relevant memories and formats them as a prompt-safe block:
```
<user_memory>
[1] (SEMANTIC) User prefers Python 3.11+
[2] (PREFERENCE) Use dark theme
</user_memory>
```

## Document RAG

The same memory system handles document chunks:
- Uploaded documents are chunked (800 chars, 100 overlap)
- Chunks are embedded and stored in `document_chunks` / `document_embeddings`
- `retrieve_document_context()` fetches relevant chunks with similarity scores
