# Coolify Deployment and Production Infrastructure (Phase 4)

> Production-ready, secure, and resilient deployment guide for AEVRIX using [Coolify](https://coolify.io/), Docker, PostgreSQL (with pgvector), and Nginx.

---

## 1. Architecture & Execution Overview

AEVRIX is deployed as a multi-service containerized architecture orchestrated via Docker Compose within Coolify. The frontend acts as a unified single-origin entrypoint, serving the React SPA and reverse-proxying API traffic to the FastAPI backend over an isolated internal Docker bridge network.

```mermaid
flowchart TD
    User([Internet / Clients]) -->|HTTPS :443| Proxy[Coolify Traefik Reverse Proxy<br/>Automated TLS / Let's Encrypt]
    
    subgraph Host [Coolify Host]
        Proxy -->|HTTP :80| Frontend[aevrix-frontend<br/>Nginx Alpine + React SPA]
        
        subgraph InternalNet [Isolated Docker Network: aevrix_internal]
            Frontend -->|proxy /api/ -> :8000| Backend[aevrix-backend<br/>FastAPI / Uvicorn Non-Root]
            Backend -->|SQLAlchemy Async :5432| DB[(PostgreSQL 16 + pgvector<br/>Internal Only)]
            
            Backend -.->|Persistent Job Queue| Worker[aevrix-worker<br/>Isolated Background Tasks]
            Worker -->|Job Claiming :5432| DB
        end
        
        subgraph Volumes [Persistent Named Volumes]
            DB --- V1[(postgres_data)]
            Backend --- V2[(aevrix_data: Uploads, Vectors, Artifacts)]
            Backend --- V3[(aevrix_logs: Audit & Runtime Logs)]
            Worker --- V2
            Worker --- V3
        end
    end
    
    Backend -->|Outbound HTTPS| LLM([External LLM APIs<br/>Groq / OpenAI])
    Backend -->|Bounded Outbound| Web([Target Web Targets<br/>Crawl4AI & Browser Use])
```

---

## 2. Key Production Features

1. **Zero External Database Exposure:**
   - PostgreSQL (`pgvector/pgvector:pg16`) is connected strictly to the `aevrix_internal` bridge network. Port 5432 is not bound to public host interfaces.
2. **Single-Origin Frontend Proxying:**
   - Nginx handles SPA routing, gzip compression, client security headers (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`), and reverse-proxies `/api/*` to `http://backend:8000/api/*`.
   - Streaming Server-Sent Events (SSE) for chat and task progress are supported with `proxy_buffering off;` and extended read timeouts.
3. **Non-Root Container Security:**
   - Backend processes execute as a dedicated unprivileged user (`aevrix:1000`).
   - Volumes are mounted with explicit directory permissions (`/app/data`, `/app/logs`).
4. **Environment Pre-Flight Validation:**
   - Pre-flight checks (`backend/app/core/validate_env.py`) prevent booting with placeholder secrets (`CHANGE_ME_TO_A_RANDOM_64_CHAR_STRING`) or missing database configurations.
5. **Decoupled Background Execution:**
   - Long-running research, browser automation, and mission tasks run asynchronously via persistent job queues (`WorkerPool`), surviving browser disconnections and request timeouts.
6. **Automated Backups & Disaster Recovery:**
   - Cross-platform backup scripts (`scripts/backup.py`, `scripts/backup.sh`) archive the database, uploads, and vectors with SHA-256 integrity checksums and automatic rotation.

---

## 3. Coolify Setup Guide (Step-by-Step)

### Step 1: Prerequisites
- A self-hosted Coolify instance (v4.0+) running on your server.
- A public domain or subdomain (e.g. `aevrix.yourdomain.com`) pointing via DNS `A` or `CNAME` record to your Coolify server's public IP.
- Access to your AEVRIX Git repository (GitHub/GitLab).

### Step 2: Create a New Project & Resource in Coolify
1. In the Coolify Dashboard, navigate to **Projects** and click **+ Add Resource**.
2. Select **Docker Compose**.
3. Choose your Git Source (e.g., GitHub App or Deploy Key) and select the AEVRIX repository and branch (`main`).
4. Set the **Compose File Path** to:
   ```text
   docker-compose.coolify.yml
   ```
   *(or use `docker-compose.yml`)*

### Step 3: Configure Environment Variables
Under the **Environment Variables** tab in your Coolify application, configure the following values:

```env
# Core Environment
APP_ENV=production
APP_HOST=0.0.0.0
APP_PORT=8000
DEBUG=false

# PostgreSQL Credentials (generate strong random passwords)
POSTGRES_DB=nova_db
POSTGRES_USER=aevrix_admin
POSTGRES_PASSWORD=GENERATE_STRONG_RANDOM_PASSWORD_HERE

# Application Security (64-character random hex strings)
JWT_SECRET=GENERATE_64_CHAR_RANDOM_SECRET_HEX_HERE
SECRET_KEY=GENERATE_64_CHAR_RANDOM_SECRET_HEX_HERE

# LLM Provider Configuration
LLM_PROVIDER=openai
LLM_API_KEY=YOUR_ACTUAL_LLM_API_KEY
LLM_MODEL=openai/gpt-oss-20b
LLM_BASE_URL=https://api.groq.com/openai/v1

# CORS Allowed Origins (your frontend public domain)
CORS_ORIGINS=https://aevrix.yourdomain.com

# Memory & Embeddings
MEMORY_BACKEND=pgvector
EMBEDDING_PROVIDER=fastembed

# Autonomous Tool Capabilities
BROWSER_USE_ENABLED=true
BROWSER_USE_HEADLESS=true
CRAWL4AI_ENABLED=true

# Storage and Workers
MAX_FILE_UPLOAD_MB=50
WORKER_ENABLED=true
WORKER_COUNT=2
```

> [!TIP]
> Generate secure 64-character random keys using Python:
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

### Step 4: Configure Domains & SSL
1. Under the **frontend** service in Coolify:
   - In **Domains**, enter your public domain: `https://aevrix.yourdomain.com`.
   - Ensure the internal port is set to `80`.
2. Coolify will automatically provision an SSL certificate via Let's Encrypt and route incoming HTTPS traffic through Traefik to the frontend Nginx container.

### Step 5: Deploy
Click **Deploy**. Coolify will:
1. Pull the repository code.
2. Build the production backend and frontend images.
3. Start the PostgreSQL container and wait for the `pg_isready` health check.
4. Start the backend container, run non-destructive database initialization, and confirm health.
5. Start the frontend container and bind it to the Traefik reverse proxy.

---

## 4. Database Migrations

AEVRIX incorporates automated non-destructive schema synchronization at startup (`init_db()`), creating any missing tables or columns without dropping existing data.

To run migrations manually via Alembic:

```bash
# Execute within the backend container:
docker compose exec backend alembic upgrade head

# Check current migration revision:
docker compose exec backend alembic current
```

### Zero-Downtime Migration Policy
- Always deploy backward-compatible migrations (add nullable columns, add new tables).
- Never rename or drop existing active columns in a single deployment step.
- Database state persists in the named Docker volume `aevrix_postgres_data` across container redeployments and restarts.

---

## 5. Backup & Disaster Recovery

AEVRIX includes dedicated backup and restore tooling located in `scripts/`:

### Automated Backup Execution
```bash
# Run backup script (creates compressed bundle + SHA-256 checksum):
python scripts/backup.py --output-dir /var/backups/aevrix --retention 7

# Or use the Linux shell script:
./scripts/backup.sh /var/backups/aevrix 7
```

### Cron Schedule Example
Add a daily cron job to your host machine:
```bash
0 3 * * * docker compose -f /path/to/docker-compose.yml exec -T backend python scripts/backup.py --output-dir /app/data/backups --retention 14
```

### Restoration Procedure
To restore from a backup bundle:
```bash
# 1. Stop active services:
docker compose stop backend worker

# 2. Run restoration:
python scripts/restore.py /var/backups/aevrix/aevrix_backup_20261009_081423.tar.gz

# 3. Restart services:
docker compose start backend worker
```

---

## 6. Health Checks & Observability

| Probe | Endpoint | Target Container | Purpose |
|---|---|---|---|
| Frontend Liveness | `GET /nginx-health` | `frontend:80` | Confirms Nginx server is alive |
| Application Liveness | `GET /health` | `backend:8000` | Process liveness check |
| Application Readiness | `GET /api/health` | `backend:8000` | Verifies PostgreSQL DB connectivity & latency |
| Worker & Engine Health | `GET /api/production/health/ready` | `backend:8000` | Checks worker pool, queues, and schedulers |
| Deep Diagnostics | `GET /api/production/health/deep` | `backend:8000` | Full diagnostic report (admin only) |

### Viewing Production Logs
- **Coolify UI:** Select the application, click **Logs**, and view live streams per service.
- **Docker CLI:**
  ```bash
  docker compose logs -f backend
  docker compose logs -f frontend
  docker compose logs -f worker
  ```

---

## 7. Updates, Rollbacks & Scaling

### Safe Redeployment
1. In Coolify, click **Redeploy** or trigger deployment via Git webhook.
2. Coolify rebuilds images and starts the new containers.
3. Healthcheck probes verify backend database connectivity before switching traffic.

### Rollback Procedure
If a deployment fails:
1. In Coolify, select the **Deployments** tab and click **Redeploy** on the last known-good commit.
2. Because persistent data and databases reside in named volumes (`aevrix_postgres_data`, `aevrix_persistent_data`), your documents, user accounts, and memory stay intact.
