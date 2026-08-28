# NOVA Agent - Architecture

## Overview

NOVA is a production-grade AI Agent platform that combines conversational AI, autonomous agents, multi-agent orchestration, workflows, computer use, and advanced intelligence features.

## System Architecture

```
Internet
    ↓
Reverse Proxy / CDN (nginx)
    ↓
Frontend (React + Vite)
    ↓
API Gateway (FastAPI)
    ↓
Authentication (JWT + API Keys)
    ↓
Authorization (RBAC)
    ↓
Intent Understanding
    ↓
Context Manager
    ↓
Memory + RAG + Knowledge
    ↓
Planner
    ↓
Permission / Safety Check
    ↓
Task Manager
    ↓
Orchestrator
    ↓
Agents (Research, Coding, Data, Writing, Computer, Verification)
    ↓
Tools (Web, Files, Code Execution, Memory)
    ↓
Computer Use (Browser Automation)
    ↓
Observation
    ↓
Verification
    ↓
Replanning
    ↓
Task Result
    ↓
Memory / Task Outcome
    ↓
User Response
```

## Components

### Frontend
- **React 18** with Vite 5
- **Tailwind CSS** for styling
- **SSE Streaming** for real-time chat
- **Responsive Design** with dark theme

### Backend
- **FastAPI** with async/await
- **SQLAlchemy** with async support
- **JWT Authentication** with refresh tokens
- **RBAC Authorization**

### Database
- **PostgreSQL** (production)
- **SQLite** (development)
- **Alembic** for migrations

### Agent System
- **NovaAgent**: Main orchestrator
- **Agent Loop**: Multi-step execution
- **Planner**: Goal decomposition
- **Tool Registry**: 23+ tools
- **Memory System**: Hybrid retrieval

### Intelligence Layer
- **Intent Classification**
- **Context Management**
- **Hybrid RAG**
- **Knowledge Graph**
- **Personalization**
- **Adaptive Routing**

### Workflow Engine
- **Workflow Definition**
- **Trigger System**
- **Condition Evaluation**
- **Execution Engine**
- **Recovery Manager**

### Computer Use
- **Session Management**
- **Action Execution**
- **Screenshot Capture**
- **Permission Control**
- **Safety Checks**

## Security Architecture

### Authentication
- JWT tokens with expiration
- API key authentication
- Session management
- Password hashing (PBKDF2)

### Authorization
- Role-based access control (RBAC)
- User isolation
- Project isolation
- Resource ownership checks

### Security Controls
- Rate limiting
- Input validation
- SSRF protection
- File upload validation
- Code execution sandboxing
- Audit logging

## Data Flow

### Chat Flow
1. User sends message
2. Authentication verified
3. Intent classified
4. Context assembled
5. Memory retrieved
6. Agent plans execution
7. Tools executed
8. Response generated
9. Verification performed
10. Memory updated
11. Response streamed to user

### Task Flow
1. User creates task
2. Task validated
3. Plan generated
4. Subtasks created
5. Agents assigned
6. Execution monitored
7. Results aggregated
8. Verification performed
9. Task completed
10. Outcome stored

## Deployment

### Development
```bash
# Backend
cd backend
pip install -r requirements.txt
uvicorn backend.app.main:app --reload

# Frontend
cd frontend
npm install
npm run dev
```

### Production
```bash
docker-compose up -d
```

## Configuration

Environment variables are used for configuration:
- `APP_ENV`: Environment (development/staging/production)
- `DATABASE_URL`: Database connection
- `JWT_SECRET`: JWT signing secret
- `LLM_API_KEY`: LLM provider API key
- `LLM_PROVIDER`: LLM provider (openai/mock)

See `.env.example` for all configuration options.
