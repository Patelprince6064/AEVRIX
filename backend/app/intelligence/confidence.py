"""Confidence estimation engine."""
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


class ConfidenceLevel(str, Enum):
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


@dataclass
class ConfidenceSignal:
    name: str
    value: float
    weight: float = 1.0
    description: str = ""


@dataclass
class ConfidenceEstimate:
    overall_confidence: float
    level: ConfidenceLevel
    signals: List[ConfidenceSignal] = field(default_factory=list)
    should_ask_user: bool = False
    reasoning: str = ""


class ConfidenceEngine:
    """Estimates confidence in answers and actions using multiple signals."""

    def __init__(
        self,
        high_threshold: float = 0.80,
        medium_threshold: float = 0.55,
        low_threshold: float = 0.30,
        ask_user_threshold: float = 0.25,
    ):
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold
        self.low_threshold = low_threshold
        self.ask_user_threshold = ask_user_threshold

    def estimate(
        self,
        retrieval_scores: Optional[List[float]] = None,
        source_agreement: float = 0.5,
        verification_passed: Optional[bool] = None,
        tool_reliability: float = 0.8,
        model_confidence: Optional[float] = None,
        has_grounding: bool = False,
        uncertainty_flags: Optional[List[str]] = None,
    ) -> ConfidenceEstimate:
        signals: List[ConfidenceSignal] = []

        if retrieval_scores:
            avg_retrieval = sum(retrieval_scores) / len(retrieval_scores)
            signals.append(ConfidenceSignal(
                name="retrieval_quality",
                value=avg_retrieval,
                weight=1.2,
                description=f"Average retrieval score: {avg_retrieval:.2f}",
            ))

        signals.append(ConfidenceSignal(
            name="source_agreement",
            value=source_agreement,
            weight=1.0,
            description="Agreement between sources",
        ))

        if verification_passed is not None:
            signals.append(ConfidenceSignal(
                name="verification",
                value=1.0 if verification_passed else 0.2,
                weight=1.5,
                description="Verification result",
            ))

        signals.append(ConfidenceSignal(
            name="tool_reliability",
            value=tool_reliability,
            weight=0.8,
            description="Tool execution reliability",
        ))

        if model_confidence is not None:
            signals.append(ConfidenceSignal(
                name="model_confidence",
                value=model_confidence,
                weight=1.0,
                description="Model self-reported confidence",
            ))

        if has_grounding:
            signals.append(ConfidenceSignal(
                name="grounding",
                value=0.9,
                weight=1.3,
                description="Answer grounded in retrieved evidence",
            ))
        else:
            signals.append(ConfidenceSignal(
                name="grounding",
                value=0.4,
                weight=1.3,
                description="No evidence grounding",
            ))

        if not signals:
            overall = 0.5
        else:
            total_weight = sum(s.weight for s in signals)
            overall = sum(s.value * s.weight for s in signals) / total_weight if total_weight > 0 else 0.5

        if uncertainty_flags:
            penalty = len(uncertainty_flags) * 0.08
            overall = max(0.0, overall - penalty)
            signals.append(ConfidenceSignal(
                name="uncertainty_penalty",
                value=-penalty,
                weight=1.0,
                description=f"{len(uncertainty_flags)} uncertainty flags detected",
            ))

        overall = max(0.0, min(1.0, overall))

        level = self._confidence_level(overall)
        should_ask = overall < self.ask_user_threshold or uncertainty_flags is not None and len(uncertainty_flags) >= 3

        reasoning_parts = []
        for s in sorted(signals, key=lambda x: abs(x.value * x.weight), reverse=True):
            reasoning_parts.append(f"{s.name}: {s.description}")

        return ConfidenceEstimate(
            overall_confidence=overall,
            level=level,
            signals=signals,
            should_ask_user=should_ask,
            reasoning="; ".join(reasoning_parts),
        )

    def _confidence_level(self, score: float) -> ConfidenceLevel:
        if score >= self.high_threshold:
            return ConfidenceLevel.VERY_HIGH
        if score >= self.medium_threshold:
            return ConfidenceLevel.HIGH
        if score >= 0.45:
            return ConfidenceLevel.MEDIUM
        if score >= self.low_threshold:
            return ConfidenceLevel.LOW
        return ConfidenceLevel.VERY_LOW

    def should_ground_in_evidence(self, confidence: ConfidenceEstimate) -> bool:
        return confidence.overall_confidence < self.medium_threshold

    def should_cite_sources(self, confidence: ConfidenceEstimate) -> bool:
        return confidence.overall_confidence < self.high_threshold

    def should_warn_uncertain(self, confidence: ConfidenceEstimate) -> bool:
        return confidence.overall_confidence < self.low_threshold
