# Phase 7 — NOVA Self-Evaluation, Verification, Reflection & Quality Control

## Overview
Phase 7 introduces an automated quality control and verification layer for NOVA. Before delivering important outputs to the user, NOVA automatically verifies factual claims, checks mathematical calculations, inspects artifact deliverables, critiques requirements coverage, scores multi-dimensional quality, and executes automated self-reflection and retries when quality defects are diagnosed.

---

## Architecture Pipeline

```
Agent Execution Finished
         │
         ▼
┌───────────────────────────────┐
│       EvaluationService       │
└──────────────┬────────────────┘
               │
   ┌───────────┴───────────┐
   ▼                       ▼
EvidenceCollector    TaskEvaluator (Requirements)
   │                       │
   └───────────┬───────────┘
               ▼
┌───────────────────────────────┐
│     Verifier & AST Engine     │ (Claims, Calculations, Code Outputs)
└──────────────┬────────────────┘
               │
   ┌───────────┴───────────┐
   ▼                       ▼
Critic (Defects/Gaps)  ConsistencyChecker (Contradictions)
   │                       │
   └───────────┬───────────┘
               ▼
┌───────────────────────────────┐
│         QualityScorer         │ (6 Dimensions: 0.0 – 1.0)
└──────────────┬────────────────┘
               │
         Quality Gate
               │
       ┌───────┴───────┐
       ▼               ▼
    [ PASS ]        [ FAIL / DEFECTS ]
       │               │
       │               ▼
       │        ReflectionEngine
       │               │
       │               ▼
       │        RetryController (Max Retries: 3)
       │               │
       │        ┌──────┴──────┐
       │        ▼             ▼
       │     [ Retry ]   [ Graceful Fallback ]
       │        │             │
       ▼        ▼             ▼
  Persist Database Record & Stream SSE Events to Client UI
```

---

## Key Modules & Responsibilities

1. **`backend.app.evaluation.models`**:
   - `EvaluationStatus`: `pass`, `fail`, `needs_revision`, `uncertain`, `blocked`.
   - `EvidenceType`: `tool_result`, `file`, `document`, `web_source`, `calculation`, `code_output`, `database`, `user_statement`.
   - `VerificationState`: `verified`, `partially_verified`, `unsupported`, `contradicted`, `uncertain`.
   - `FailureType`: `tool_error`, `validation_error`, `data_error`, `code_error`, `network_error`, `missing_information`, `verification_failure`, `contradiction`.
   - `QualityScore`: multi-dimensional metrics (`task_completion`, `correctness`, `evidence_quality`, `requirement_coverage`, `consistency`, `artifact_validity`, `overall_score`).

2. **`backend.app.evaluation.policies`**:
   - `AdaptiveEvaluationRouter`: Classifies tasks into `LOW`, `MEDIUM`, or `HIGH` rigor without slow LLM calls.
   - `EvaluationPolicy`: Configures gate thresholds (minimum score 0.65).

3. **`backend.app.evaluation.evidence`**:
   - `EvidenceCollector`: Gathers provenance from observations, tool results, generated files, web sources, and code sandboxes.

4. **`backend.app.evaluation.evaluator`**:
   - `TaskEvaluator`: Extracts functional, calculation, artifact, and citation requirements, verifying fulfillment against evidence.

5. **`backend.app.evaluation.verifier`**:
   - `Verifier`: Deterministic arithmetic verification using safe Python AST parsing (no dangerous `eval()`), claim-evidence lexical matching, and code stdout verification.

6. **`backend.app.evaluation.critic`**:
   - `Critic`: Scans for empty responses, missing requirements, failed tool outputs, and unresolved placeholders (`[TODO]`, `[INSERT]`).

7. **`backend.app.evaluation.validator`**:
   - `ArtifactValidator`: Validates genuine existence of output files on disk, non-zero file sizes, and memory persistence.

8. **`backend.app.evaluation.consistency`**:
   - `ConsistencyChecker`: Detects contradictions between responses and captured tool evidence or internal numeric assertions.

9. **`backend.app.evaluation.scoring`**:
   - `QualityScorer`: Computes scores with hard penalty caps for critical issues or factual contradictions.

10. **`backend.app.evaluation.retry` & `reflection`**:
    - `RetryController`: Enforces configurable retry limits (`MAX_AGENT_RETRIES = 3`).
    - `ReflectionEngine`: Formulates structured recovery strategies while strictly keeping internal chain-of-thought private from end-users.

11. **`backend.app.evaluation.service`**:
    - `EvaluationService`: Top-level orchestrator connecting all modules and persisting evaluations, issues, verifications, and retries into the database.

---

## Database Schema Extensions

- **`evaluations`** (`EvaluationDB`): Stores overall score, status, dimension breakdown, and summary.
- **`evaluation_issues`** (`EvaluationIssueDB`): Stores detected defects, severity, and suggested fixes.
- **`verification_results`** (`VerificationResultDB`): Stores claim-by-claim verification states.
- **`retry_attempts`** (`RetryAttemptDB`): Audits automated recovery actions.

---

## API Endpoints

- `GET /api/tasks/{task_id}/evaluation` — Retrieve latest evaluation report.
- `GET /api/tasks/{task_id}/evaluation/issues` — List issues found.
- `GET /api/tasks/{task_id}/evaluation/verifications` — List claim verifications.
- `GET /api/tasks/{task_id}/retries` — List reflection retry history.
- `POST /api/tasks/{task_id}/verify` — Trigger manual on-demand evaluation.

---

## Frontend Components

Located in `frontend/src/components/Evaluation/`:
- `VerificationStatus.jsx` — Status badge (PASS / FAIL / REVISION / EVALUATING).
- `QualityIndicator.jsx` — Overall score and per-dimension bars.
- `IssueList.jsx` — Collapsible list of detected issues with severity badges.
- `EvidenceList.jsx` — Collapsible evidence sources feed.
- `VerificationDetails.jsx` — Expandable claim-by-claim verification states.
- `RetryIndicator.jsx` — Active self-correction indicator.
- `EvaluationPanel.jsx` — Composite panel embedded in `AgentActivityPanel.jsx`.
