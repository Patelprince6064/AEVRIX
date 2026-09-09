# Deployment Guide

## Development

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
cp .env.example .env
python -m uvicorn backend.app.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173 | Backend: http://localhost:8000

## Production (Docker)

AEVRIX includes a `docker-compose.yml` with three services:

### Services

| Service | Image | Port |
|---------|-------|------|
| `postgres` | postgres:16-alpine | 5432 |
| `backend` | Custom build | 8000 |
| `frontend` | Custom build | 80 |

### Steps

1. Configure environment:
```bash
cp .env.example .env
# Set POSTGRES_PASSWORD, JWT_SECRET, SECRET_KEY, LLM_API_KEY
```

2. Start all services:
```bash
docker compose up -d
```

3. Verify health:
```bash
curl http://localhost:8000/health
```

### Environment Variables

Required for production:
- `POSTGRES_PASSWORD` — Database password
- `JWT_SECRET` — 64-character random string
- `SECRET_KEY` — 64-character random string
- `LLM_API_KEY` — LLM provider API key

Optional:
- `LLM_PROVIDER` — "openai" (default)
- `LLM_MODEL` — Model identifier
- `LLM_BASE_URL` — Custom API endpoint
- `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` — Google OAuth
- `CORS_ORIGINS` — Comma-separated allowed origins

## Database

- **Dev**: SQLite (`nova.db`) — zero configuration
- **Prod**: PostgreSQL with pgvector extension for vector search
- Connection string: `postgresql+asyncpg://user:pass@host:5432/db`
- Auto-initialization on startup (creates tables and default roles)

## Production Features

The backend includes these production features (Phase 23):
- Worker pool for background job processing
- Distributed locking for coordination
- Backpressure and rate limiting
- Health checks and readiness probes
- Structured logging with request IDs
- Metrics collection (HTTP requests, durations, errors)
- Graceful shutdown with request draining

## Reverse Proxy

For production, place behind nginx or similar:

```nginx
server {
    listen 80;
    server_name your-domain.com;

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location / {
        proxy_pass http://frontend:80;
    }
}
```

## Monitoring

- Health endpoint: `/api/health`
- Production status: `/api/production/health`
- Metrics: `/api/production/metrics` (if enabled)
- Scheduler status: `/api/scheduler/health`
