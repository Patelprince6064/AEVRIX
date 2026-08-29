# AEVRIX — Autonomous AI Agent

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18+-61DAFB?logo=react&logoColor=black)](https://reactjs.org/)
[![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4+-38B2AC?logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **AEVRIX** is an autonomous AI Agent platform designed to transform natural-language goals into controlled multi-step task execution, combining conversational AI, autonomous agents, multi-agent orchestration, workflows, computer use, and advanced intelligence features.

---

## Features

### Core Capabilities
- **Chat**: Real-time streaming responses with SSE
- **Reasoning**: Multi-step planning and execution
- **Search**: Web search and knowledge retrieval
- **Code**: Sandboxed code execution
- **Memory**: Persistent memory with hybrid retrieval
- **RAG**: Retrieval-Augmented Generation

### Agent System
- **Research Agent**: Web research and analysis
- **Coding Agent**: Code generation and execution
- **Data Agent**: Data analysis and visualization
- **Writing Agent**: Content creation
- **Computer Agent**: Browser automation
- **Verification Agent**: Output validation

### Advanced Features
- **Multi-Agent Orchestration**: Complex task decomposition
- **Workflows**: Automated task pipelines
- **Computer Use**: Browser automation and desktop interaction
- **Knowledge Graph**: Entity and relationship tracking
- **Personalization**: Adaptive user preferences

### Security
- **Authentication**: JWT + API Key support
- **Authorization**: Role-based access control
- **User Isolation**: Complete data isolation
- **Audit Logging**: Security event tracking
- **Rate Limiting**: Abuse prevention

---

## Architecture

```text
User
  ↓
Frontend (React + Vite + Tailwind)
  ↓
API Gateway (FastAPI)
  ↓
Authentication (JWT / API Key)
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
Agents
  ↓
Tools
  ↓
Computer Use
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

---

## Project Structure

```text
AEVRIX/
│
├── frontend/                     # React + Vite Frontend
│   ├── src/
│   │   ├── components/           # UI Components
│   │   ├── pages/                # Page Components
│   │   ├── context/              # State Providers
│   │   ├── services/             # API Services
│   │   └── hooks/                # Custom Hooks
│   └── package.json
│
├── backend/                      # FastAPI Backend
│   ├── app/
│   │   ├── api/routes/           # API Endpoints
│   │   ├── agents/               # Agent Implementations
│   │   ├── auth/                 # Authentication
│   │   ├── core/                 # Configuration
│   │   ├── db/                   # Database Models
│   │   ├── memory/               # Memory System
│   │   ├── intelligence/         # Intelligence Layer
│   │   ├── workflows/            # Workflow Engine
│   │   ├── orchestration/        # Multi-Agent Orchestration
│   │   └── services/             # Business Logic
│   ├── alembic/                  # Database Migrations
│   └── requirements.txt
│
├── agent/                        # Agent Core
│   ├── core/                     # Agent Loop, Planner
│   ├── tools/                    # Tool Implementations
│   ├── models/                   # LLM Providers
│   └── memory/                   # Memory Management
│
├── sandbox/                      # Code Execution Sandbox
│
├── tests/                        # Test Suite
│
├── docs/                         # Documentation
│
├── docker-compose.yml            # Docker Configuration
└── .env.example                  # Environment Template
```

---

## Quick Start

### Development

1. **Clone Repository**
   ```bash
   git clone <repository-url>
    cd aevrix-agent
   ```

2. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start Backend**
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn backend.app.main:app --reload
   ```

4. **Start Frontend**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

5. **Access Application**
   - Frontend: http://localhost:5173
   - API Docs: http://localhost:8000/docs

### Production

1. **Configure Environment**
   ```bash
   cp .env.example .env
   # Update with production values
   ```

2. **Deploy with Docker**
   ```bash
   docker-compose up -d --build
   ```

3. **Run Migrations**
   ```bash
   docker-compose exec backend python -m alembic upgrade head
   ```

---

## API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login
- `POST /api/auth/logout` - Logout
- `GET /api/auth/me` - Get current user

### Chat
- `POST /api/chat` - Send message
- `POST /api/chat/stream` - Stream response

### Conversations
- `GET /api/conversations` - List conversations
- `POST /api/conversations` - Create conversation
- `GET /api/conversations/{id}` - Get conversation
- `PATCH /api/conversations/{id}` - Update conversation
- `DELETE /api/conversations/{id}` - Delete conversation

### Files
- `POST /api/files/upload` - Upload file
- `GET /api/files` - List files
- `GET /api/files/{id}` - Get file info
- `GET /api/files/{id}/preview` - Preview file
- `DELETE /api/files/{id}` - Delete file

### Memory
- `GET /api/memory` - List memories
- `POST /api/memory` - Create memory
- `GET /api/memory/search` - Search memories
- `GET /api/memory/{id}` - Get memory
- `PATCH /api/memory/{id}` - Update memory
- `DELETE /api/memory/{id}` - Delete memory

### Projects
- `GET /api/projects` - List projects
- `POST /api/projects` - Create project
- `GET /api/projects/{id}` - Get project
- `PATCH /api/projects/{id}` - Update project
- `DELETE /api/projects/{id}` - Delete project

### Workflows
- `GET /api/workflows` - List workflows
- `POST /api/workflows` - Create workflow
- `POST /api/workflows/{id}/run` - Run workflow

### Admin
- `GET /api/admin/health` - System health
- `GET /api/admin/users` - List users
- `GET /api/admin/audit-logs` - Audit logs

### Usage
- `GET /api/usage/summary` - Usage summary
- `GET /api/usage/tasks` - Task usage

---

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| APP_ENV | Environment | development |
| APP_HOST | Bind host | 0.0.0.0 |
| APP_PORT | Bind port | 8000 |
| DEBUG | Debug mode | false |
| JWT_SECRET | JWT secret | CHANGE_ME |
| DATABASE_URL | Database URL | sqlite+aiosqlite:///./nova.db |
| LLM_PROVIDER | LLM provider | mock |
| LLM_API_KEY | LLM API key | |
| LLM_MODEL | LLM model | gpt-4o-mini |

---

## Security

### Authentication
- JWT tokens with 24-hour expiration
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

---

## Testing

### Run Tests
```bash
cd backend
pytest
```

### Test Coverage
- Unit tests
- Integration tests
- API tests
- Security tests

---

## Documentation

- [Architecture](docs/architecture.md)
- [Security](docs/security.md)
- [Deployment](docs/deployment.md)
- [API Reference](docs/api.md)

---

## License

MIT License
