# Adaptive Routing

## Overview

Routes tasks to optimal agent, model, and execution strategy based on historical performance.

## Routing Signals

- Task complexity (simple/moderate/complex/multi_step/long_running)
- Agent success rates
- Tool reliability
- Model capabilities
- Context size
- Security requirements

## Execution Strategies

- **Single Agent**: Simple tasks
- **Multi Agent**: Complex tasks with verification
- **Parallel**: Independent subtasks
- **Workflow**: Long-running scheduled tasks

## Model Tiers

- **Efficient**: Simple Q&A, classification (low cost)
- **Balanced**: Code, analysis, writing (medium cost)
- **Powerful**: Complex reasoning, planning (high cost)

## Configuration

```python
ENABLE_ADAPTIVE_ROUTING = True
MIN_ROUTING_SAMPLE_SIZE = 5
```
