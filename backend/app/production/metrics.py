"""Metrics collection system for observability."""
import asyncio
import logging
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from backend.app.core.config import get_settings

logger = logging.getLogger("nova.production.metrics")
settings = get_settings()


class MetricsCollector:
    """In-memory metrics collector with periodic persistence."""

    def __init__(self):
        self._counters: Dict[str, int] = defaultdict(int)
        self._gauges: Dict[str, float] = {}
        self._histograms: Dict[str, List[float]] = defaultdict(list)
        self._labels: Dict[str, Dict[str, str]] = {}
        self._flush_interval = 60.0
        self._running = False
        self._flush_task: Optional[asyncio.Task] = None

    def start(self) -> None:
        """Start periodic flush to database."""
        if not settings.METRICS_ENABLED:
            return
        self._running = True
        self._flush_task = asyncio.create_task(self._flush_loop())
        logger.info("Metrics collector started")

    def stop(self) -> None:
        """Stop periodic flush."""
        self._running = False
        if self._flush_task:
            self._flush_task.cancel()

    def increment(self, name: str, value: int = 1, labels: Optional[Dict[str, str]] = None) -> None:
        """Increment a counter."""
        key = self._make_key(name, labels)
        self._counters[key] += value
        if labels:
            self._labels[key] = labels

    def gauge(self, name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Set a gauge value."""
        key = self._make_key(name, labels)
        self._gauges[key] = value
        if labels:
            self._labels[key] = labels

    def histogram(self, name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Record a histogram value."""
        key = self._make_key(name, labels)
        self._histograms[key].append(value)
        # Keep only recent values
        if len(self._histograms[key]) > 1000:
            self._histograms[key] = self._histograms[key][-500:]
        if labels:
            self._labels[key] = labels

    def _make_key(self, name: str, labels: Optional[Dict[str, str]] = None) -> str:
        if labels:
            label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
            return f"{name}{{{label_str}}}"
        return name

    def get_counter(self, name: str) -> int:
        return self._counters.get(name, 0)

    def get_gauge(self, name: str) -> Optional[float]:
        return self._gauges.get(name)

    def get_histogram_stats(self, name: str) -> Dict[str, float]:
        values = self._histograms.get(name, [])
        if not values:
            return {"count": 0, "min": 0, "max": 0, "avg": 0, "p50": 0, "p95": 0, "p99": 0}
        sorted_vals = sorted(values)
        count = len(sorted_vals)
        return {
            "count": count,
            "min": sorted_vals[0],
            "max": sorted_vals[-1],
            "avg": sum(sorted_vals) / count,
            "p50": sorted_vals[int(count * 0.5)] if count > 0 else 0,
            "p95": sorted_vals[int(count * 0.95)] if count > 1 else sorted_vals[-1],
            "p99": sorted_vals[int(count * 0.99)] if count > 1 else sorted_vals[-1],
        }

    def get_all_metrics(self) -> Dict[str, Any]:
        """Get all current metrics."""
        metrics = {
            "counters": dict(self._counters),
            "gauges": dict(self._gauges),
            "histograms": {},
        }
        for name in self._histograms:
            metrics["histograms"][name] = self.get_histogram_stats(name)
        return metrics

    async def _flush_loop(self) -> None:
        """Periodically flush metrics to database."""
        while self._running:
            try:
                await asyncio.sleep(self._flush_interval)
                await self._flush_to_db()
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.warning("Metrics flush error: %s", e)

    async def _flush_to_db(self) -> None:
        """Flush current metrics to database."""
        if not self._counters and not self._gauges:
            return

        try:
            from backend.app.db.database import AsyncSessionLocal
            from backend.app.db.models import MetricsDB

            now = datetime.now(tz=timezone.utc)
            async with AsyncSessionLocal() as session:
                # Flush counters
                for name, value in self._counters.items():
                    metric = MetricsDB(
                        metric_name=name,
                        metric_type="counter",
                        value=float(value),
                        labels_json="{}",
                        recorded_at=now,
                    )
                    session.add(metric)

                # Flush gauges
                for name, value in self._gauges.items():
                    metric = MetricsDB(
                        metric_name=name,
                        metric_type="gauge",
                        value=value,
                        labels_json="{}",
                        recorded_at=now,
                    )
                    session.add(metric)

                await session.commit()

            # Reset counters after flush
            self._counters.clear()
            logger.debug("Metrics flushed to database")

        except Exception as e:
            logger.warning("Failed to flush metrics: %s", e)


class Timer:
    """Context manager for timing operations."""

    def __init__(self, collector: MetricsCollector, name: str, labels: Optional[Dict[str, str]] = None):
        self.collector = collector
        self.name = name
        self.labels = labels
        self.start_time = 0.0

    def __enter__(self):
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        duration_ms = (time.perf_counter() - self.start_time) * 1000
        self.collector.histogram(self.name, duration_ms, self.labels)
        if exc_type:
            self.collector.increment(f"{self.name}_errors", labels=self.labels)


_metrics: Optional[MetricsCollector] = None


def get_metrics() -> MetricsCollector:
    global _metrics
    if _metrics is None:
        _metrics = MetricsCollector()
    return _metrics
