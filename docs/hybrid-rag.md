# Hybrid RAG Architecture

## Overview

NOVA's hybrid RAG combines semantic search, keyword search, metadata filtering, and reranking for optimal document retrieval.

## Pipeline

```
Query
    ↓
Query Analyzer (determines search strategy)
    ↓
┌─────────────────────────────────┐
│  Semantic Search (vector DB)    │
│  + Keyword Search (SQL LIKE)    │
│  + Metadata Filtering           │
└─────────────────────────────────┘
    ↓
Result Merging (deduplication)
    ↓
Reranker (multi-signal scoring)
    ↓
Relevance Filter
    ↓
Top-K Results
```

## Reranking Signals

- **Semantic similarity** (35%): Vector cosine distance
- **Keyword overlap** (20%): Term frequency overlap
- **Metadata relevance** (15%): Title/section matches
- **Source quality** (15%): Authority and verification
- **Freshness** (10%): Recency of document
- **User relevance** (5%): Ownership relevance

## Search Modes

- **Semantic**: Best for broad, conceptual queries
- **Keyword**: Best for specific code/symbol lookups
- **Hybrid**: Balanced approach (default)

## Configuration

```python
MAX_RETRIEVAL_RESULTS = 10
RERANK_TOP_K = 10
CACHE_TTL = 300.0
SEMANTIC_CACHE_TTL = 600.0
```
