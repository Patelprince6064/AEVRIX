# NOVA Agent - Deployment Guide

## Prerequisites

- Docker and Docker Compose
- Python 3.11+
- Node.js 20+
- PostgreSQL 16+ (production)

## Development Setup

### 1. Clone Repository
```bash
git clone <repository-url>
cd nova-agent
```

### 2. Environment Configuration
```bash
cp .env.example .env
# Edit .env with your configuration
```

### 3. Backend Setup
```bash
cd backend
pip install -r requirements.txt
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### 5. Database Setup
```bash
cd backend
python -m alembic upgrade head
```

## Production Deployment

### Docker Deployment

#### 1. Configure Environment
```bash
cp .env.example .env
# Edit .env with production values
```

#### 2. Build and Start
```bash
docker-compose up -d --build
```

#### 3. Run Migrations
```bash
docker-compose exec backend python -m alembic upgrade head
```

#### 4. Verify Deployment
```bash
curl http://localhost:8000/api/health
```

### Manual Deployment

#### 1. Backend
```bash
cd backend
pip install -r requirements.txt
gunicorn backend.app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
```

#### 2. Frontend
```bash
cd frontend
npm run build
# Serve dist/ with nginx or similar
```

#### 3. Database
```bash
cd backend
python -m alembic upgrade head
```

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| APP_ENV | Environment | development |
| APP_HOST | Bind host | 0.0.0.0 |
| APP_PORT | Bind port | 8000 |
| DEBUG | Debug mode | false |
| DATABASE_URL | Database URL | sqlite+aiosqlite:///./nova.db |
| JWT_SECRET | JWT secret | CHANGE_ME |
| LLM_PROVIDER | LLM provider | mock |
| LLM_API_KEY | LLM API key | |
| LLM_MODEL | LLM model | gpt-4o-mini |

### Production Configuration

For production, update:
1. `APP_ENV=production`
2. `DEBUG=false`
3. `DATABASE_URL` to PostgreSQL
4. `JWT_SECRET` to secure random string
5. `LLM_API_KEY` to real API key
6. `CORS_ORIGINS` to your domain

## Monitoring

### Health Checks
- `GET /api/health` - Basic health check
- `GET /api/health/live` - Liveness probe
- `GET /api/health/ready` - Readiness probe

### Logs
- Application logs: stdout/stderr
- Access logs: via nginx
- Audit logs: database

### Metrics
- Request count
- Response time
- Error rate
- Queue depth
- Worker health

## Backup

### Database Backup
```bash
# PostgreSQL
pg_dump nova_db > backup.sql

# SQLite
cp nova.db nova_backup.db
```

### Restore
```bash
# PostgreSQL
psql nova_db < backup.sql

# SQLite
cp nova_backup.db nova.db
```

## Scaling

### Horizontal Scaling
- Scale backend instances
- Use load balancer
- Share database
- Use Redis for cache

### Vertical Scaling
- Increase CPU/memory
- Optimize queries
- Add indexes
- Connection pooling

## Troubleshooting

### Common Issues

1. **Database connection failed**
   - Check DATABASE_URL
   - Verify database is running
   - Check credentials

2. **Authentication errors**
   - Verify JWT_SECRET is set
   - Check token expiration
   - Verify user is active

3. **LLM errors**
   - Check LLM_API_KEY
   - Verify LLM_PROVIDER
   - Check API quota

4. **File upload errors**
   - Check storage permissions
   - Verify file size limits
   - Check disk space
