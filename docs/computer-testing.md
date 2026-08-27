# Computer Use Testing

## Test Structure

```
tests/computer_use/
├── test_manager.py       # Session lifecycle, action execution, checkpoints
├── test_safety.py        # Safety policies, permissions, validation
├── test_components.py    # Planner, verifier, recovery, observer, screenshots
├── test_agent.py         # ComputerUseAgent unit tests
└── test_api.py           # API endpoint integration tests
```

## Test Categories

### Unit Tests (113 total)
- **Safety**: Risk levels, loop detection, CAPTCHA detection, click validation
- **Permissions**: Domain control, action control, approval requirements
- **Validation**: Action type validation, parameter validation, target validation
- **Planning**: Goal decomposition, plan advancement, action conversion
- **Verification**: Action result verification, navigation verification
- **Recovery**: Error handling, strategy selection, max attempts
- **Observation**: Page observation, DOM parsing, change detection
- **Screenshots**: Capture, storage, retrieval, cleanup
- **Sessions**: Create, start, pause, resume, cancel, terminate
- **Actions**: Navigate, click, type, scroll, screenshot, tabs

### Integration Tests
- **API**: All 15+ endpoints tested with httpx AsyncClient
- **Agent**: ComputerUseAgent execution with mocked backend

## Running Tests

```bash
# All computer-use tests
python -m pytest tests/computer_use/ -v

# Specific test file
python -m pytest tests/computer_use/test_safety.py -v

# With coverage
python -m pytest tests/computer_use/ --cov=backend/app/computer_use
```

## Regression Testing

Phase 10 maintains backward compatibility with all 620 existing Phase 1-9 tests.
