"""
CATERYA Telemetry & Observability
===================================
OpenTelemetry-based tracing, metrics, and structured logging.

Features
--------
- Distributed tracing for every evaluation call
- Prometheus-compatible metrics export
- Structured JSON logging with correlation IDs
- Evaluation history store (in-memory + optional Redis)
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Generator, List, Optional

logger = logging.getLogger("caterya.telemetry")


# ---------------------------------------------------------------------------
# Structured logging
# ---------------------------------------------------------------------------

class CATERYALogger:
    """Structured JSON logger with correlation ID support."""

    def __init__(self, name: str = "caterya", level: int = logging.INFO) -> None:
        self._logger = logging.getLogger(name)
        self._logger.setLevel(level)

        if not self._logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(_JSONFormatter())
            self._logger.addHandler(handler)

    def info(self, msg: str, **kwargs: Any) -> None:
        self._logger.info(msg, extra={"extra_fields": kwargs})

    def warning(self, msg: str, **kwargs: Any) -> None:
        self._logger.warning(msg, extra={"extra_fields": kwargs})

    def error(self, msg: str, **kwargs: Any) -> None:
        self._logger.error(msg, extra={"extra_fields": kwargs})

    def debug(self, msg: str, **kwargs: Any) -> None:
        self._logger.debug(msg, extra={"extra_fields": kwargs})


class _JSONFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        if hasattr(record, "extra_fields"):
            payload.update(record.extra_fields)
        return json.dumps(payload)


# ---------------------------------------------------------------------------
# Simple in-process span / tracer (OTel-compatible interface)
# ---------------------------------------------------------------------------

@dataclass
class Span:
    """Lightweight telemetry span."""
    name: str
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    span_id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    start_time: float = field(default_factory=time.perf_counter)
    end_time: Optional[float] = None
    attributes: Dict[str, Any] = field(default_factory=dict)
    events: List[Dict[str, Any]] = field(default_factory=list)
    status: str = "OK"

    def set_attribute(self, key: str, value: Any) -> None:
        self.attributes[key] = value

    def add_event(self, name: str, **attrs: Any) -> None:
        self.events.append({"name": name, "timestamp": time.perf_counter(), **attrs})

    def finish(self) -> None:
        self.end_time = time.perf_counter()

    @property
    def duration_ms(self) -> float:
        if self.end_time is None:
            return (time.perf_counter() - self.start_time) * 1000
        return (self.end_time - self.start_time) * 1000

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "duration_ms": round(self.duration_ms, 2),
            "attributes": self.attributes,
            "events": self.events,
            "status": self.status,
        }


class CATERYATracer:
    """
    OpenTelemetry-compatible tracer.

    If the `opentelemetry-sdk` package is installed, this tracer
    automatically delegates to it. Otherwise it uses the built-in
    lightweight Span implementation above.
    """

    def __init__(self, service_name: str = "caterya") -> None:
        self.service_name = service_name
        self._otel_tracer = self._try_otel(service_name)
        self._spans: List[Span] = []

    def _try_otel(self, service_name: str):
        try:
            from opentelemetry import trace
            from opentelemetry.sdk.trace import TracerProvider
            from opentelemetry.sdk.trace.export import ConsoleSpanExporter, SimpleSpanProcessor

            provider = TracerProvider()
            provider.add_span_processor(SimpleSpanProcessor(ConsoleSpanExporter()))
            trace.set_tracer_provider(provider)
            return trace.get_tracer(service_name)
        except ImportError:
            return None

    @contextmanager
    def start_span(self, name: str, **attributes: Any) -> Generator[Span, None, None]:
        """Context manager that starts and automatically finishes a span."""
        if self._otel_tracer:
            with self._otel_tracer.start_as_current_span(name) as otel_span:
                span = Span(name=name, attributes=dict(attributes))
                for k, v in attributes.items():
                    otel_span.set_attribute(k, str(v))
                try:
                    yield span
                finally:
                    span.finish()
                    self._spans.append(span)
        else:
            span = Span(name=name, attributes=dict(attributes))
            try:
                yield span
            except Exception as exc:
                span.status = f"ERROR: {exc}"
                raise
            finally:
                span.finish()
                self._spans.append(span)
                logger.debug("Span finished: %s | %.1f ms", name, span.duration_ms)

    def get_spans(self) -> List[Dict[str, Any]]:
        return [s.to_dict() for s in self._spans]


# ---------------------------------------------------------------------------
# Prometheus-compatible metrics collector
# ---------------------------------------------------------------------------

class CATERYAMetrics:
    """
    Lightweight Prometheus-compatible metrics collector.

    If `prometheus_client` is installed, registers real gauges/histograms.
    Otherwise stores in-process for inspection.
    """

    def __init__(self, namespace: str = "caterya") -> None:
        self.namespace = namespace
        self._data: Dict[str, List[float]] = {}
        self._prom = self._try_prom(namespace)

    def _try_prom(self, namespace: str):
        try:
            from prometheus_client import Gauge, Histogram, Summary
            return {
                "cos_gauge": Gauge(f"{namespace}_open_score", "CATERYA Open Score"),
                "eval_duration": Histogram(
                    f"{namespace}_evaluation_duration_seconds",
                    "Evaluation duration",
                    buckets=[0.1, 0.5, 1.0, 5.0, 10.0, 30.0],
                ),
                "pillar_gauge": {
                    p: Gauge(f"{namespace}_{p}_score", f"Pillar {p} score")
                    for p in ["bias_fairness", "interpretability", "robustness", "transparency"]
                },
            }
        except ImportError:
            return None

    def record_evaluation(
        self,
        cos: float,
        pillar_scores: Dict[str, float],
        duration_seconds: float,
    ) -> None:
        """Record a completed evaluation."""
        self._data.setdefault("cos", []).append(cos)
        self._data.setdefault("duration", []).append(duration_seconds)
        for pillar, score in pillar_scores.items():
            self._data.setdefault(pillar, []).append(score)

        if self._prom:
            self._prom["cos_gauge"].set(cos)
            self._prom["eval_duration"].observe(duration_seconds)
            for pillar, score in pillar_scores.items():
                if pillar in self._prom["pillar_gauge"]:
                    self._prom["pillar_gauge"][pillar].set(score)

    def stats(self) -> Dict[str, Any]:
        """Return descriptive statistics for all recorded metrics."""
        import statistics
        result = {}
        for key, values in self._data.items():
            if values:
                result[key] = {
                    "count": len(values),
                    "mean": round(statistics.mean(values), 4),
                    "min": round(min(values), 4),
                    "max": round(max(values), 4),
                    "stdev": round(statistics.stdev(values), 4) if len(values) > 1 else 0.0,
                }
        return result


# ---------------------------------------------------------------------------
# Evaluation History Store
# ---------------------------------------------------------------------------

class EvaluationHistory:
    """
    In-memory evaluation history with optional Redis persistence.

    Useful for tracking COS trends over time and detecting model drift.
    """

    def __init__(self, max_records: int = 1000, redis_url: Optional[str] = None) -> None:
        self.max_records = max_records
        self._records: List[Dict[str, Any]] = []
        self._redis = self._try_redis(redis_url) if redis_url else None

    def _try_redis(self, url: str):
        try:
            import redis
            return redis.from_url(url, decode_responses=True)
        except ImportError:
            logger.warning("redis package not installed; using in-memory history only.")
            return None

    def record(self, evaluation_id: str, cos: float, pillar_scores: Dict[str, float], context: str) -> None:
        entry = {
            "evaluation_id": evaluation_id,
            "timestamp": time.time(),
            "cos": cos,
            "context": context,
            **{f"pillar_{k}": v for k, v in pillar_scores.items()},
        }
        self._records.append(entry)
        if len(self._records) > self.max_records:
            self._records.pop(0)

        if self._redis:
            try:
                self._redis.lpush("caterya:history", json.dumps(entry))
                self._redis.ltrim("caterya:history", 0, self.max_records - 1)
            except Exception as e:
                logger.warning("Redis write failed: %s", e)

    def get_trend(self, last_n: int = 50) -> List[Dict[str, Any]]:
        """Return the last N evaluation records."""
        return self._records[-last_n:]

    def detect_drift(self, window: int = 20, threshold: float = 0.05) -> Dict[str, Any]:
        """
        Detect COS drift over the last `window` records.

        Returns a dict with drift status and magnitude.
        """
        if len(self._records) < window * 2:
            return {"drift_detected": False, "reason": "Insufficient history"}

        recent = [r["cos"] for r in self._records[-window:]]
        baseline = [r["cos"] for r in self._records[-2 * window:-window]]

        import statistics
        recent_mean = statistics.mean(recent)
        baseline_mean = statistics.mean(baseline)
        delta = abs(recent_mean - baseline_mean)

        return {
            "drift_detected": delta > threshold,
            "delta": round(delta, 4),
            "recent_mean_cos": round(recent_mean, 4),
            "baseline_mean_cos": round(baseline_mean, 4),
            "threshold": threshold,
        }
