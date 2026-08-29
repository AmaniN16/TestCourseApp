from __future__ import annotations

import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from .events import EventCategory, EventSeverity, MonitoringEvent

@dataclass
class _OperationStats:
    # Performance tallies for an operation

    count: int = 0
    errors: int = 0
    total_time: float = 0.0
    min_time: float = float("inf")
    max_time: float = 0.0

    def record(self, elapsed_time: float, is_error: bool ):
        self.count += 1
        if is_error:
            self.errors += 1
        self.total_time += elapsed_time
        self.min_time = min(self.min_time, elapsed_time)
        self.max_time = max(self.max_time, elapsed_time)

    @property
    def avg_time(self):
        return self.total_time / self.count if self.count else 0.0

class Bugzot:
    def __init__(self, source: str = "enterprise_app"):
        self._default_source = source
        self._lock = threading.Lock()
        self._events: list[MonitoringEvent] = []
        self._op_stats: dict[str, _OperationStats] = {}
        self._outcome_counts: dict[str, int] = {}
        self._started_at = datetime.now()

    # evaluate the **
    def record_event(self, category: EventCategory, severity: EventSeverity, message: str, source: str | None = None, **context: Any):
        event = MonitoringEvent(
            category=category,
            severity=severity,
            message=message,
            source=source or self._default_source,
            context=context
        )
        with self._lock:
            self._events.append(event)
        return event

    def record_validation_error(self, message: str, **context: Any) -> MonitoringEvent:
        return self.record_event(EventCategory.VALIDATION_ERROR, EventSeverity.WARNING, message, **context)

    def record_duplicate_registration(self, message: str, **context: Any) -> MonitoringEvent:
        return self.record_event(EventCategory.DUPLICATE_REGISTRATION, EventSeverity.WARNING, message, **context)

    def record_capacity_error(self, message: str, **context: Any) -> MonitoringEvent:
        return self.record_event(EventCategory.CAPACITY_ERROR, EventSeverity.WARNING, message, **context)

    def record_application_error(self, message: str, **context: Any) -> MonitoringEvent:
        return self.record_event(EventCategory.APPLICATION_ERROR, EventSeverity.ERROR, message, **context)

    def record_transaction_failure(self, message: str, **context: Any) -> MonitoringEvent:
        return self.record_event(EventCategory.TRANSACTION_FAILURE, EventSeverity.ERROR, message, **context)

    def record_system_failure(self, message: str, **context: Any) -> MonitoringEvent:
        return self.record_event(EventCategory.SYSTEM_FAILURE, EventSeverity.CRITICAL, message, **context)

    # Event log
    @property
    def events(self) -> tuple[MonitoringEvent, ...]:
        with self._lock:
            return tuple(self._events)

    def events_by_category(self, category: EventCategory) -> list[MonitoringEvent]:
        return [e for e in self.events if e.category is category]

    def category_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for event in self.events:
            counts[event.category.value] = counts.get(event.category.value, 0) + 1
        return counts

    def severity_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for event in self.events:
            counts[event.severity.value] = counts.get(event.severity.value, 0) + 1
        return counts

    # Performance monitoring
    @contextmanager
    def measure(self, operation: str, outcome: str | None = None):
        start = time.perf_counter()
        errored = False
        try:
            yield
        except Exception:
            errored = True
            raise
        finally:
            elapsed_time = (time.perf_counter() - start) * 1000.0
            self.record_transaction(operation, elapsed_time, errored, outcome)

    def record_transaction(self, operation: str, elapsed_time: float, is_error: bool = False, outcome: str | None = None):
        with self._lock:
            stats = self._op_stats.setdefault(operation, _OperationStats())
            stats.record(elapsed_time, is_error)
            if outcome is not None:
                self._outcome_counts[outcome] = self._outcome_counts.get(outcome, 0) + 1

    def operation_stats(self) -> dict[str, _OperationStats]:
        with self._lock:
            return dict(self._op_stats)

    def outcome_counts(self) -> dict[str, int]:
        with self._lock:
            return dict(self._outcome_counts)

    def oeprations_per_second(self, operation: str):
        stats = self.operation_stats().get(operation)
        if not stats or stats.total_time == 0:
            return 0.0
        return stats.count / (stats.total_time / 1000.0)

    def event_report(self, limit: int | None = None):
        # Print event report
        events = self.events
        lines = [
            "Bugzot - Event Log Report",
            "=" * 78,
            f"Generated : {datetime.now():%Y-%m-%d %H:%M:%S}",
            f"Total events recorded : {len(events)}",
            "",
            "By severity:",
        ]
        for sev, count in sorted(self.severity_counts().items()):
            lines.append(f"  {sev:10}: {count}")
        lines += ["", "By category:"]
        for cat, count in sorted(self.category_counts().items()):
            lines.append(f"  {cat:24}: {count}")

        shown = events if limit is None else events[-limit:]
        heading = "Recorded events" + (f" (most recent {len(shown)} of {len(events)})" if limit else "")
        lines += ["", heading + ":", "-" * 78]
        lines += [e.format_line() for e in shown] or ["  (none)"]
        return "\n".join(lines)

    def performance_report(self):
        stats = self.operation_stats()
        outcomes = self.outcome_counts()
        uptime_s = (datetime.now() - self._started_at).total_seconds()
        total_transactions = sum(s.count for s in stats.values())
        total_errors = sum(s.errors for s in stats.values())

        lines = [
                "Bugzot - Performance Report",
                "=" * 78,
                f"Generated : {datetime.now():%Y-%m-%d %H:%M:%S}",
                f"Monitoring since : {self._started_at:%Y-%m-%d %H:%M:%S} ",
                f"({uptime_s:.1f}s)",
                f"Total transactions : {total_transactions}"
                f"Total errors : {total_errors}",
                "",
                "Per-operation performance:",
                "-" * 78,
                f"{'operation':28}|{'count':>7}|{'errors':>8}|{'avg time':>10}|{'min time':>10}|{'max time':>10}"
            ]

        for name, s in sorted(stats.items()):
            min_time = 0.0 if s.min_time == float("inf") else s.min_time
            lines.append(f"{name:28}|{s.count:>7} | {s.errors:>8} | {s.avg_time:>10} | {s.min_time:>10} | {s.max_time:>10}")
            thoroughput = self.oeprations_per_second(name)
            lines.append(f"{' -> throughput':28}{thoroughput:>7.1f} transactions/s")

        if outcomes:
            lines += ["", "Transactions outcomes:", "-" * 78]
            for outcome, count in sorted(outcomes.items()):
                percentage = (count / total_transactions * 100.0) if total_transactions else 0.0
                lines.append(f" {outcome:22}: {count:>5} ({percentage:5.1f})%")
        return "\n".join(lines)

    def reset(self):
        # Clear all events
        with self._lock:
            self._events.clear()
            self._op_stats.clear()
            self._outcome_counts.clear()
            self._started_at = datetime.now() 

    def __repr__(self):
        with self._lock:
            return (
                f"Bugzot(source={self._default_source!r}), "
                f"events={len(self._events)}, operations={len(self._op_stats)}"
            )
