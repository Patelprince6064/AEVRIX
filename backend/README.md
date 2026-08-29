# AEVRIX Backend Service

FastAPI-powered asynchronous backend for AEVRIX Agent.

## Features
- **Clean Separation of Concerns**: Agent logic is isolated from HTTP routes.
- **Async Database Persistence**: SQLAlchemy with async SQLite for development and async PostgreSQL for production.
- **Server-Sent Events (SSE)**: Real-time token streaming to frontend clients.
- **Structured Error Handling**: Unified error response schemas.
- **Safe Structured Logging**: Request timings and state without leaking API keys.

## Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
```

### 3. Run Development Server
```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

Interactive API documentation will be available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
