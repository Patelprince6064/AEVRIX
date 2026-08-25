"""Evaluation policies, thresholds, and adaptive evaluation level routing."""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from backend.app.evaluation.models import EvaluationLevel


@dataclass
class EvaluationPolicy:
    """Configurable gates and thresholds for self-evaluation."""
    min_quality_score: float = 0.65
    min_requirement_coverage: float = 0.70
    min_evidence_confidence: float = 0.50
    strict_arithmetic: bool = True
    require_artifact_validation: bool = True
    max_retries: int = 3
    max_reflection_cycles: int = 3
    enabled_gates: List[str] = field(default_factory=lambda: [
        "requirement_gate",
        "evidence_gate",
        "correctness_gate",
        "consistency_gate",
        "artifact_gate",
    ])


class AdaptiveEvaluationRouter:
    """Determines evaluation rigor (LOW, MEDIUM, HIGH) based on task characteristics."""

    @staticmethod
    def route_task(
        user_goal: str,
        plan: Optional[Dict[str, Any]] = None,
        tool_count: int = 0,
        has_code_execution: bool = False,
        has_file_ops: bool = False,
    ) -> EvaluationLevel:
        """Heuristically assign evaluation level without making unnecessary LLM calls."""
        goal_lower = user_goal.lower().strip()
        length = len(goal_lower.split())

        # 1. High rigor conditions: code execution, data processing, file creation, finance/calc, multi-tool workflows
        high_rigor_keywords = [
            "calculate", "code", "script", "analyze", "dataset", "csv", "json",
            "file", "upload", "download", "write a program", "database", "sql",
            "scrape", "extract", "research", "verify", "compare", "execute",
        ]
        if has_code_execution or has_file_ops or tool_count >= 2:
            return EvaluationLevel.HIGH
        if any(kw in goal_lower for kw in high_rigor_keywords):
            return EvaluationLevel.HIGH

        # 2. Low rigor: casual conversation, brief single-turn questions, greetings
        casual_greetings = ["hi", "hello", "hey", "who are you", "what can you do", "thanks", "thank you", "bye"]
        if length <= 5 and any(goal_lower.startswith(g) for g in casual_greetings):
            return EvaluationLevel.LOW
        if length <= 8 and "?" in goal_lower and not any(kw in goal_lower for kw in ["how to", "why does", "explain"]):
            return EvaluationLevel.LOW

        # 3. Medium rigor: standard informational queries, simple summaries
        return EvaluationLevel.MEDIUM
