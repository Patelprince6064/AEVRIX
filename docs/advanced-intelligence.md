# Phase 11 — Advanced Intelligence, RAG, Personalization & Adaptive Learning

## Overview

Phase 11 upgrades NOVA's intelligence layer with advanced context management, hybrid RAG, knowledge graphs, user personalization, adaptive routing, and continuous learning from execution signals.

## Architecture

```
User Request
    ↓
Intent Understanding (IntentClassifier)
    ↓
Entity Extraction (EntityExtractor)
    ↓
Context Manager (IntelligenceContextManager)
    ↓
┌─────────────────────────────────────────┐
│  Memory Retrieval (Enhanced Memory)     │
│  Knowledge Retrieval (Hybrid RAG)       │
│  Task History Retrieval                 │
│  Project Context                        │
│  User Preferences                       │
└─────────────────────────────────────────┘
    ↓
Context Ranking (ContextRanker)
    ↓
Context Compression (ContextCompressor)
    ↓
Budget Management (ContextBudgetManager)
    ↓
Confidence Estimation (ConfidenceEngine)
    ↓
Adaptive Routing (AdaptiveRouter)
    ↓
Agent/Tool Execution
    ↓
Evaluation & Verification
    ↓
Learning Signals → Performance Analytics → Adaptive Routing
```

## Components

### 1. Context Manager (`context_manager.py`)
Orchestrates the full intelligence pipeline: intent → entities → retrieval → ranking → compression → budget → confidence.

### 2. Intent Classifier (`intent.py`)
Classifies user requests into intent types (question, task, feedback, memory command, etc.) and estimates task complexity.

### 3. Entity Extractor (`entity_extractor.py`)
Extracts structured entities: files, URLs, technologies, time references, project references, code blocks.

### 4. Hybrid RAG (`hybrid_rag.py`)
Combines semantic search, keyword search, metadata filtering, and reranking for optimal retrieval.

### 5. Query Rewriter (`query_rewriter.py`)
Rewrites and expands queries for better retrieval coverage.

### 6. Knowledge Graph (`knowledge_graph.py`)
Optional graph-based knowledge for relational queries (project → uses → technology).

### 7. Document Intelligence (`document_intelligence.py`)
Intelligent document chunking by headings, code blocks, paragraphs, or fixed size.

### 8. User Profile (`user_profile.py`)
Structured user preferences with explicit/inferred learning and negative preferences.

### 9. Enhanced Memory (`memory_enhanced.py`)
Memory types, importance scoring, confidence management, conflict resolution, and expiration.

### 10. Project Knowledge (`project_knowledge.py`)
Project-level knowledge: documents, decisions, tasks, workflows, technologies.

### 11. Performance Analytics (`performance_analytics.py`)
Tracks agent and tool performance for adaptive routing decisions.

### 12. Adaptive Router (`adaptive_router.py`)
Routes tasks to optimal agent, model, and execution strategy based on performance data.

### 13. Adaptive Planner (`adaptive_planner.py`)
Creates and replans execution plans using historical workflow signals.

### 14. Confidence Engine (`confidence_engine.py`)
Estimates confidence in answers using multiple signals; flags uncertainty.

### 15. Personalization (`personalization.py`)
Adapts response style, detail, and format to user preferences.

### 16. Security (`security.py`)
Memory poisoning defense, RAG injection defense, user/project data isolation.

### 17. Cache (`cache.py`)
Retrieval caching with semantic matching for repeated queries.

### 18. Telemetry (`telemetry.py`)
Tracks retrieval, context, task, and personalization metrics.

### 19. Intelligence Service (`service.py`)
Unified facade orchestrating all Phase 11 components.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/intelligence/context` | POST | Build optimized context |
| `/api/intelligence/search` | POST | Hybrid RAG search |
| `/api/intelligence/route` | POST | Route task to agent/model |
| `/api/intelligence/plan` | POST | Create execution plan |
| `/api/intelligence/personalize` | POST | Personalize response |
| `/api/intelligence/safety-check` | POST | Check content safety |
| `/api/intelligence/feedback` | POST | Record user feedback |
| `/api/intelligence/stats` | GET | Get intelligence stats |
| `/api/intelligence/dashboard` | GET | Get dashboard metrics |
| `/api/intelligence/query-rewrite` | POST | Rewrite query |
| `/api/intelligence/cache/stats` | GET | Cache statistics |
| `/api/projects` | GET/POST | List/create projects |
| `/api/projects/:id` | GET/PATCH/DELETE | Manage project |
| `/api/projects/:id/stats` | GET | Project statistics |
| `/api/projects/:id/entities` | GET/POST | Project entities |
| `/api/projects/:id/search` | POST | Search project knowledge |
| `/api/projects/:id/context` | GET | Get project context |

## Security

- Memory poisoning defense blocks malicious external content
- RAG injection defense sanitizes retrieved content
- User isolation prevents cross-user data leakage
- Project isolation prevents cross-project data leakage
- External content never modifies trusted instructions
- Current user instructions always override learned preferences

## Configuration

All Phase 11 settings are in `backend/app/core/config.py` under the "Phase 11" section. Key settings:

- `INTELLIGENCE_ENABLED`: Master switch
- `MAX_CONTEXT_TOKENS`: Context budget (default: 12000)
- `CACHE_TTL`: Cache lifetime (default: 300s)
- `CONFIDENCE_THRESHOLD`: Minimum confidence for actions (default: 0.55)
- `ENABLE_KNOWLEDGE_GRAPH`: Enable graph support (default: True)
- `ENABLE_ADAPTIVE_ROUTING`: Enable routing optimization (default: True)
