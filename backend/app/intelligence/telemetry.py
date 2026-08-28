"""Intelligence telemetry for tracking performance metrics."""
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nova.intelligence.telemetry")


@dataclass
class TelemetryEvent:
    event_type: str
    timestamp: float
    duration_ms: float = 0.0
    success: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    user_id: str = ""
    project_id: str = ""


@dataclass
class RetrievalMetrics:
    total_queries: int = 0
    successful_retrievals: int = 0
    average_latency_ms: float = 0.0
    average_results_count: float = 0.0
    cache_hit_rate: float = 0.0
    average_relevance_score: float = 0.0


@dataclass
class IntelligenceMetrics:
    retrieval: RetrievalMetrics = field(default_factory=RetrievalMetrics)
    total_context_builds: int = 0
    average_context_tokens: int = 0
    compression_rate: float = 0.0
    model_routing_accuracy: float = 0.0
    task_success_rate: float = 0.0
    verification_pass_rate: float = 0.0
    average_task_duration: float = 0.0
    memory_hit_rate: float = 0.0
    personalization_applied: int = 0


class IntelligenceTelemetry:
    """Collects and aggregates intelligence layer telemetry."""

    def __init__(self, max_events: int = 10000):
        self.max_events = max_events
        self._events: List[TelemetryEvent] = []
        self._metrics = IntelligenceMetrics()
        self._retrieval_latencies: List[float] = []
        self._context_sizes: List[int] = []
        self._task_durations: List[float] = []
        self._cache_hits = 0
        self._cache_misses = 0

    def record_retrieval(
        self,
        query: str,
        latency_ms: float,
        results_count: int,
        relevance_score: float = 0.0,
        cache_hit: bool = False,
        user_id: str = "",
    ) -> None:
        self._events.append(TelemetryEvent(
            event_type="retrieval",
            timestamp=time.time(),
            duration_ms=latency_ms,
            success=results_count > 0,
            metadata={
                "query_length": len(query),
                "results_count": results_count,
                "relevance_score": relevance_score,
                "cache_hit": cache_hit,
            },
            user_id=user_id,
        ))

        self._retrieval_latencies.append(latency_ms)
        if len(self._retrieval_latencies) > 1000:
            self._retrieval_latencies = self._retrieval_latencies[-500:]

        self._metrics.retrieval.total_queries += 1
        if results_count > 0:
            self._metrics.retrieval.successful_retrievals += 1

        total = self._metrics.retrieval.total_queries
        self._metrics.retrieval.average_latency_ms = (
            sum(self._retrieval_latencies) / len(self._retrieval_latencies)
        )
        self._metrics.retrieval.average_results_count = (
            (self._metrics.retrieval.average_results_count * (total - 1) + results_count) / total
        )

        if cache_hit:
            self._cache_hits += 1
        else:
            self._cache_misses += 1

        total_cache = self._cache_hits + self._cache_misses
        self._metrics.retrieval.cache_hit_rate = self._cache_hits / total_cache if total_cache > 0 else 0.0

        self._metrics.retrieval.average_relevance_score = (
            (self._metrics.retrieval.average_relevance_score * (total - 1) + relevance_score) / total
        )

    def record_context_build(
        self,
        tokens: int,
        was_compressed: bool = False,
        user_id: str = "",
    ) -> None:
        self._events.append(TelemetryEvent(
            event_type="context_build",
            timestamp=time.time(),
            metadata={"tokens": tokens, "compressed": was_compressed},
            user_id=user_id,
        ))

        self._context_sizes.append(tokens)
        if len(self._context_sizes) > 1000:
            self._context_sizes = self._context_sizes[-500:]

        self._metrics.total_context_builds += 1
        total = self._metrics.total_context_builds
        self._metrics.average_context_tokens = (
            (self._metrics.average_context_tokens * (total - 1) + tokens) / total
        )

    def record_task_outcome(
        self,
        task_id: str,
        success: bool,
        duration: float,
        verification_passed: Optional[bool] = None,
        user_id: str = "",
    ) -> None:
        self._events.append(TelemetryEvent(
            event_type="task_outcome",
            timestamp=time.time(),
            duration_ms=duration * 1000,
            success=success,
            metadata={
                "task_id": task_id,
                "verification_passed": verification_passed,
            },
            user_id=user_id,
        ))

        self._task_durations.append(duration)
        if len(self._task_durations) > 1000:
            self._task_durations = self._task_durations[-500:]

        total = self._metrics.total_context_builds + 1
        self._metrics.task_success_rate = (
            (self._metrics.task_success_rate * (total - 1) + (1.0 if success else 0.0)) / total
        )

        if verification_passed is not None:
            self._metrics.verification_pass_rate = (
                (self._metrics.verification_pass_rate * (total - 1) + (1.0 if verification_passed else 0.0)) / total
            )

        self._metrics.average_task_duration = sum(self._task_durations) / len(self._task_durations)

    def record_personalization(self, user_id: str, style: str) -> None:
        self._metrics.personalization_applied += 1
        self._events.append(TelemetryEvent(
            event_type="personalization",
            timestamp=time.time(),
            metadata={"style": style},
            user_id=user_id,
        ))

    def get_metrics(self) -> IntelligenceMetrics:
        return self._metrics

    def get_recent_events(self, limit: int = 50, event_type: Optional[str] = None) -> List[TelemetryEvent]:
        events = self._events
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        return events[-limit:]

    def get_summary(self) -> Dict[str, Any]:
        return {
            "total_events": len(self._events),
            "retrieval": {
                "total_queries": self._metrics.retrieval.total_queries,
                "success_rate": (
                    self._metrics.retrieval.successful_retrievals / max(1, self._metrics.retrieval.total_queries)
                ),
                "average_latency_ms": self._metrics.retrieval.average_latency_ms,
                "cache_hit_rate": self._metrics.retrieval.cache_hit_rate,
            },
            "context": {
                "total_builds": self._metrics.total_context_builds,
                "average_tokens": self._metrics.average_context_tokens,
            },
            "tasks": {
                "success_rate": self._metrics.task_success_rate,
                "verification_pass_rate": self._metrics.verification_pass_rate,
                "average_duration_s": self._metrics.average_task_duration,
            },
            "personalization_applied": self._metrics.personalization_applied,
        }

    def clear(self) -> None:
        self._events.clear()
        self._retrieval_latencies.clear()
        self._context_sizes.clear()
        self._task_durations.clear()
        self._cache_hits = 0
        self._cache_misses = 0
        self._metrics = IntelligenceMetrics()
