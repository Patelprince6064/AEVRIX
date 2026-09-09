# Testing Guide

## Test Structure

Tests are organized by subsystem in `tests/`:

```
tests/
├── agent/           # Agent execution tests
├── agents/          # Individual agent tests
├── backend/         # Backend integration tests
├── browser/         # Browser automation tests
├── computer_use/    # Computer-use tests
├── documents/       # Document generation tests
├── evaluation/      # Evaluation system tests
├── files/           # File operation tests
├── intelligence/    # RAG and intelligence tests
├── jobs/            # Job queue tests
├── memory/          # Memory system tests
├── orchestration/   # Multi-agent orchestration tests
├── sandbox/         # Sandbox policy tests
├── skills/          # Skills system tests
├── tools/           # Tool system tests
├── workflows/       # Workflow engine tests
├── conftest.py      # Shared fixtures
└── test_phase*.py   # Phase-specific integration tests
```

## Running Tests

```bash
# From project root
python -m pytest tests/ -v

# Run specific subsystem
python -m pytest tests/memory/ -v
python -m pytest tests/orchestration/ -v

# Run with coverage
python -m pytest tests/ --cov=backend --cov-report=term-missing

# Run specific test file
python -m pytest tests/test_phase22.py -v
```

## Test Framework

- **pytest** with **pytest-asyncio** for async test support
- Shared fixtures in `conftest.py` (database sessions, test clients)
- Database tests use SQLite in-memory for isolation

## Test Categories

| Category | Tests |
|----------|-------|
| Unit | Agent behavior, memory operations, policy validation |
| Integration | API endpoints, database operations, service interactions |
| Phase | End-to-end tests for each development phase (14-23) |

## Writing Tests

1. Place tests in the appropriate subdirectory
2. Use `@pytest.mark.asyncio` for async tests
3. Use database session fixtures from `conftest.py`
4. Test both success and error paths
5. Verify database state changes, not just responses

## Coverage

Key areas with test coverage:
- Memory CRUD, search, forget operations
- Orchestration task decomposition and execution
- Workflow engine DAG validation and execution
- Sandbox policy validation
- Browser session management
- Scheduler task lifecycle
- Mission creation, planning, and execution
