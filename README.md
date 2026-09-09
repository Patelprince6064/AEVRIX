# AEVRIX

**Production-Ready Autonomous AI Agent Platform**

AEVRIX is a full-stack autonomous AI agent platform built with FastAPI (Python) and React (Vite). It provides persistent memory, planning, tool calling, RAG, multi-agent orchestration, workflows, skills, browser automation, document/artifact generation, scheduling, missions, and security sandboxing.

## Architecture

- **Backend**: FastAPI + SQLAlchemy (async) + SQLite/PostgreSQL
- **Frontend**: React 18 + Vite + Tailwind CSS
- **Agent Engine**: Multi-agent orchestration with planning, tool calling, verification, and adaptive recovery
- **RAG**: Document ingestion (PDF, DOCX, CSV, XLSX) with chunking, embeddings, and semantic retrieval
- **Security**: JWT auth, Google OAuth, role-based access, sandboxing, SSRF/prompt injection protection

## Key Capabilities

| Capability | Status |
|---|---|
| Chat & Context | Working |
| Persistent Memory | Working |
| Planning & Replanning | Working |
| Tool Calling (web search, Python exec, browser, file ops) | Working |
| RAG (document upload, chunking, embeddings, retrieval) | Working |
| Multi-Agent Orchestration | Working |
| Workflows (DAG-based) | Working |
| Skills (marketplace) | Working |
| Browser Automation | Working |
| Document/Artifact Generation (PDF, DOCX, XLSX, PPTX) | Working |
| Scheduler & Automation | Working |
| Long-Running Missions | Working |
| Security & Sandboxing | Working |
| Authentication (JWT + Google OAuth) | Working |

## Tech Stack

- Python 3.14, FastAPI, SQLAlchemy, Pydantic
- React 18, Vite, Tailwind CSS, React Router
- SQLite (dev) / PostgreSQL (prod)
- ReportLab, python-docx, openpyxl, python-pptx
- Playwright (browser automation)
- Alembic (migrations)

## Quick Start

### Backend
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env  # Configure your LLM API key
python -m uvicorn backend.app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

## API

Backend runs at http://localhost:8000

- Docs: http://localhost:8000/docs (development only)
- Health: http://localhost:8000/api/health

## Environment Variables

See `backend/.env.example` for all configuration options.

Required:
- `LLM_API_KEY` - Your LLM provider API key
- `JWT_SECRET` - Secret for JWT token signing (generate a random 64-char string)

## Project Structure

```
AEVRIX/
├── backend/
│   ├── app/
│   │   ├── api/routes/    # API endpoints
│   │   ├── agents/        # Agent implementations
│   │   ├── artifacts/     # Document generation
│   │   ├── auth/          # Authentication
│   │   ├── browser/       # Browser automation
│   │   ├── core/          # Config, logging
│   │   ├── db/            # Database models
│   │   ├── intelligence/  # RAG, context, analysis
│   │   ├── memory/        # Persistent memory
│   │   ├── mission/       # Long-running missions
│   │   ├── orchestration/ # Multi-agent orchestration
│   │   ├── scheduler/     # Task scheduling
│   │   ├── security/      # Security controls
│   │   └── workflows/     # Workflow engine
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── pages/         # Page components
│   │   ├── services/      # API services
│   │   └── context/       # React context
│   └── package.json
├── tests/                 # Test suite
└── docs/                  # Documentation
```

## License

Private - All rights reserved.
