# Troubleshooting

## Common Issues

### Backend Won't Start

**Issue**: `ModuleNotFoundError` or import errors

**Solution**: Ensure you're running from the project root and the virtual environment is activated:
```bash
cd "C:\Alpha\AI Agent"
venv\Scripts\activate
pip install -r backend\requirements.txt
python -m uvicorn backend.app.main:app --reload --port 8000
```

### Database Errors

**Issue**: `OperationalError` or table doesn't exist

**Solution**: Tables are auto-created on startup. If using PostgreSQL, ensure the database exists and the connection string is correct:
```
DATABASE_URL=postgresql+asyncpg://user:pass@host:5432/dbname
```

### LLM API Errors

**Issue**: Authentication failed or model not found

**Solution**: Check `LLM_API_KEY` and `LLM_BASE_URL` in `.env`. The default uses Groq:
```
LLM_BASE_URL=https://api.groq.com/openai/v1
LLM_MODEL=openai/gpt-oss-20b
```

### Browser Automation Fails

**Issue**: `playwright._impl._errors.Error: Browser.new_context()`

**Solution**: Install Playwright browsers:
```bash
pip install playwright
playwright install chromium
```

### Frontend Build Fails

**Issue**: `npm install` or `npm run dev` errors

**Solution**:
```bash
cd frontend
rm -rf node_modules
npm install
npm run dev
```

### Rate Limiting (429)

**Issue**: Too many requests

**Solution**: In development, limits are relaxed (60-500 req/min). In production, limits are stricter. Wait for the Retry-After period or reduce request frequency.

### Memory Search Returns Nothing

**Issue**: Memory search returns empty results

**Solution**: Check that:
1. Memory is enabled: `MEMORY_ENABLED=true`
2. Embeddings are generated (check `memory_embeddings` table)
3. Content meets minimum importance/confidence thresholds
4. User ID matches the one used during creation

### Mission Stuck in Running

**Issue**: Mission doesn't progress

**Solution**: Check for:
1. Stale worker leases (recovery loop runs every 60s)
2. Timeout limits exceeded (default 3600s)
3. All tasks blocked on dependencies
4. Check mission events via `/api/missions/{id}/events`

### Workflow Execution Fails

**Issue**: Workflow step fails repeatedly

**Solution**:
1. Check workflow execution history via API
2. Verify agent types in steps are valid
3. Check `MAX_WORKFLOW_RETRIES` setting
4. Review step-level error messages

## Debug Mode

Enable debug logging:
```
LOG_LEVEL=DEBUG
DEBUG=true
```

This enables:
- Verbose request/response logging
- SQL query logging
- Agent execution traces
- Detailed error messages

## Logs

Backend logs include:
- Structured log entries with request IDs
- Timestamps and log levels
- Error stack traces in debug mode

Check logs for `[ERROR]` or `[WARNING]` entries to diagnose issues.
