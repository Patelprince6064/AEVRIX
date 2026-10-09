# ==============================================================================
# AEVRIX Production Backend Container
# Multi-stage / Security-Hardened / Non-Root Execution
# ==============================================================================

FROM python:3.11-slim AS runtime

# Set environment flags
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    APP_HOST=0.0.0.0 \
    APP_PORT=8000 \
    APP_ENV=production

WORKDIR /app

# Install minimal OS dependencies for network health checks and PostgreSQL support
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Create dedicated non-root application user and group
RUN groupadd -g 1000 aevrix && \
    useradd -u 1000 -g aevrix -s /bin/bash -m aevrix

# Pre-create data and log directories with non-root ownership
RUN mkdir -p /app/data /app/logs /app/backend && \
    chown -R aevrix:aevrix /app

# Install Python dependencies
COPY --chown=aevrix:aevrix backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy application source code
COPY --chown=aevrix:aevrix agent/ /app/agent/
COPY --chown=aevrix:aevrix backend/ /app/backend/

# Switch to non-root user
USER aevrix

# Expose HTTP port
EXPOSE 8000

# Container healthcheck using root liveness endpoint
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD curl -f http://127.0.0.1:8000/health || exit 1

# Production ASGI server with sensible worker count and graceful shutdown timeouts
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--timeout-keep-alive", "65", "--timeout-graceful-shutdown", "30", "--log-level", "info"]
