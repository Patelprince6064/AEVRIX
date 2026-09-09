# RAG Pipeline

## Overview

AEVRIX implements a Retrieval-Augmented Generation (RAG) pipeline for document ingestion, chunking, embedding, and semantic retrieval.

## Pipeline Stages

### 1. Document Ingestion

Supported formats (via `backend/app/intelligence/document_intelligence.py`):
- **PDF**: Extracted via `pypdf`
- **DOCX**: Extracted via `python-docx`
- **CSV**: Parsed with headers
- **XLSX**: Sheet-by-sheet extraction via `openpyxl`
- **TXT/MD**: Plain text

Files are uploaded via `/api/files` and stored with SHA-256 checksums.

### 2. Chunking

- **Chunk size**: 800 characters (configurable)
- **Overlap**: 100 characters
- Stored in `document_chunks` table with page numbers and chunk indices
- Each chunk gets a content hash for deduplication

### 3. Embedding

- **Provider**: FastEmbed (default), OpenAI, or mock
- **Model**: `BAAI/bge-small-en-v1.5` (384 dimensions)
- Stored in `document_embeddings` table as JSON-serialized float arrays
- Also used for memory embeddings

### 4. Retrieval

`HybridRAGEngine` (`backend/app/intelligence/hybrid_rag.py`):

1. **Query Analysis**: `QueryAnalyzer` determines optimal search mode (semantic, keyword, or hybrid)
2. **Search**: Combines semantic vector results with keyword matches
3. **Metadata Filtering**: Filter by project, user, source type, document IDs, date range, tags
4. **Reranking**: `Reranker` scores candidates using weighted signals:
   - Semantic similarity: 35%
   - Keyword overlap: 20%
   - Metadata relevance: 15%
   - Source quality: 15%
   - Freshness: 10%
   - User relevance: 5%

### 5. Context Injection

Retrieved chunks are formatted and injected into the LLM prompt context:
```
[Doc 1] Source: report.pdf (page 3) (relevance: 0.87)
<chunk content>
```

## Configuration

Key settings in `backend/app/core/config.py`:
- `EMBEDDING_PROVIDER`: "fastembed" | "openai" | "mock"
- `EMBEDDING_MODEL`: "BAAI/bge-small-en-v1.5"
- `DOCUMENT_CHUNK_SIZE`: 800
- `DOCUMENT_CHUNK_OVERLAP`: 100
- `MAX_DOCUMENT_CHUNKS`: 8
- `MAX_KNOWLEDGE_TOKENS`: 6000
- `RERANK_TOP_K`: 10
