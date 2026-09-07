"""DAG (Directed Acyclic Graph) validation and execution ordering for workflows."""
from typing import List, Dict, Set, Optional, Tuple
from collections import defaultdict

from backend.app.workflows.definition import WorkflowDefinition, WorkflowStep, StepType
from backend.app.core.logging import logger


class DAGValidationError(Exception):
    """Raised when a workflow DAG is invalid."""
    pass


class DAGValidator:
    """Validates workflow DAG structure: cycles, missing dependencies, depth limits."""

    def __init__(self, max_depth: int = 50):
        self.max_depth = max_depth

    def validate(self, workflow: WorkflowDefinition) -> List[str]:
        errors: List[str] = []
        step_map = {s.step_id: s for s in workflow.steps}

        errors.extend(self._check_duplicate_ids(workflow))
        errors.extend(self._check_missing_dependencies(workflow, step_map))
        errors.extend(self._check_self_dependencies(workflow))
        errors.extend(self._check_cycles(workflow, step_map))
        errors.extend(self._check_depth_limit(workflow, step_map))

        return errors

    def _check_duplicate_ids(self, workflow: WorkflowDefinition) -> List[str]:
        errors: List[str] = []
        seen: Set[str] = set()
        for step in workflow.steps:
            if step.step_id in seen:
                errors.append(f"Duplicate step_id: '{step.step_id}'")
            seen.add(step.step_id)
        return errors

    def _check_missing_dependencies(
        self, workflow: WorkflowDefinition, step_map: Dict[str, WorkflowStep]
    ) -> List[str]:
        errors: List[str] = []
        for step in workflow.steps:
            for dep in step.dependencies:
                if dep not in step_map:
                    errors.append(
                        f"Step '{step.step_id}' depends on non-existent step '{dep}'"
                    )
        return errors

    def _check_self_dependencies(self, workflow: WorkflowDefinition) -> List[str]:
        errors: List[str] = []
        for step in workflow.steps:
            if step.step_id in step.dependencies:
                errors.append(f"Step '{step.step_id}' depends on itself")
        return errors

    def _check_cycles(
        self, workflow: WorkflowDefinition, step_map: Dict[str, WorkflowStep]
    ) -> List[str]:
        errors: List[str] = []
        WHITE, GRAY, BLACK = 0, 1, 2
        color: Dict[str, int] = {s.step_id: WHITE for s in workflow.steps}
        parent: Dict[str, Optional[str]] = {s.step_id: None for s in workflow.steps}

        def dfs(node_id: str) -> bool:
            color[node_id] = GRAY
            step = step_map.get(node_id)
            if step:
                for dep in step.dependencies:
                    if dep not in step_map:
                        continue
                    if color[dep] == GRAY:
                        cycle_path = [dep, node_id]
                        current = node_id
                        while parent.get(current) and parent[current] != dep:
                            current = parent[current]
                            cycle_path.append(current)
                        cycle_path.reverse()
                        errors.append(
                            f"Cycle detected: {' -> '.join(cycle_path)}"
                        )
                        return True
                    if color[dep] == WHITE:
                        parent[dep] = node_id
                        if dfs(dep):
                            return True
            color[node_id] = BLACK
            return False

        for step in workflow.steps:
            if color[step.step_id] == WHITE:
                if dfs(step.step_id):
                    break

        return errors

    def _check_depth_limit(
        self, workflow: WorkflowDefinition, step_map: Dict[str, WorkflowStep]
    ) -> List[str]:
        errors: List[str] = []
        memo: Dict[str, int] = {}

        def max_depth(step_id: str, visited: Set[str]) -> int:
            if step_id in memo:
                return memo[step_id]
            if step_id in visited:
                return 0
            step = step_map.get(step_id)
            if not step or not step.dependencies:
                memo[step_id] = 0
                return 0
            visited.add(step_id)
            max_d = 0
            for dep in step.dependencies:
                if dep in step_map:
                    d = max_depth(dep, visited.copy())
                    max_d = max(max_d, d + 1)
            memo[step_id] = max_d
            return max_d

        for step in workflow.steps:
            depth = max_depth(step.step_id, set())
            if depth > self.max_depth:
                errors.append(
                    f"Dependency depth exceeds maximum ({self.max_depth}) "
                    f"at step '{step.step_id}'"
                )

        return errors


class DAGExecutor:
    """Determines execution order and manages parallel execution groups."""

    def __init__(self):
        self._step_map: Dict[str, WorkflowStep] = {}
        self._in_degree: Dict[str, int] = {}
        self._dependents: Dict[str, List[str]] = defaultdict(list)
        self._completed: Set[str] = set()
        self._failed: Set[str] = set()
        self._running: Set[str] = set()

    def initialize(self, steps: List[WorkflowStep]) -> None:
        self._step_map = {s.step_id: s for s in steps}
        self._in_degree = {s.step_id: 0 for s in steps}
        self._dependents = defaultdict(list)
        self._completed = set()
        self._failed = set()
        self._running = set()

        for step in steps:
            for dep in step.dependencies:
                if dep in self._step_map:
                    self._in_degree[step.step_id] += 1
                    self._dependents[dep].append(step.step_id)

    def get_ready_steps(self) -> List[str]:
        ready = []
        for step_id, deg in self._in_degree.items():
            if deg == 0 and step_id not in self._completed and step_id not in self._failed and step_id not in self._running:
                ready.append(step_id)
        return ready

    def mark_completed(self, step_id: str) -> List[str]:
        self._completed.add(step_id)
        self._running.discard(step_id)
        newly_ready = []
        for dep_sid in self._dependents.get(step_id, []):
            self._in_degree[dep_sid] -= 1
            if self._in_degree[dep_sid] == 0 and dep_sid not in self._completed and dep_sid not in self._failed:
                newly_ready.append(dep_sid)
        return newly_ready

    def mark_failed(self, step_id: str) -> List[str]:
        self._failed.add(step_id)
        self._running.discard(step_id)
        blocked: List[str] = []
        self._collect_blocked(step_id, blocked, set())
        for b in blocked:
            self._failed.add(b)
        return blocked

    def _collect_blocked(self, step_id: str, blocked: List[str], visited: Set[str]) -> None:
        if step_id in visited:
            return
        visited.add(step_id)
        for dep_sid in self._dependents.get(step_id, []):
            if dep_sid not in self._completed and dep_sid not in self._failed:
                blocked.append(dep_sid)
                self._collect_blocked(dep_sid, blocked, visited)

    def mark_running(self, step_id: str) -> None:
        self._running.add(step_id)

    def is_complete(self) -> bool:
        return len(self._completed) + len(self._failed) == len(self._step_map)

    def get_all_ready(self) -> List[str]:
        return self.get_ready_steps()

    def get_execution_levels(self) -> List[List[str]]:
        in_deg = dict(self._in_degree)
        levels: List[List[str]] = []
        ready = [sid for sid, deg in in_deg.items() if deg == 0]
        visited: Set[str] = set()

        while ready:
            levels.append(sorted(ready))
            visited.update(ready)
            next_ready: List[str] = []
            for sid in ready:
                for dep_sid in self._dependents.get(sid, []):
                    in_deg[dep_sid] -= 1
                    if in_deg[dep_sid] == 0 and dep_sid not in visited:
                        next_ready.append(dep_sid)
            ready = next_ready

        return levels

    @property
    def completed_steps(self) -> Set[str]:
        return self._completed.copy()

    @property
    def failed_steps(self) -> Set[str]:
        return self._failed.copy()

    @property
    def running_steps(self) -> Set[str]:
        return self._running.copy()
