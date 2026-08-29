from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

class EventSeverity(Enum):
    # The severity of an ongoing event

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class EventCategory(Enum):
    VALIDATION_ERROR = "validation_error"
    DUPLICATE_REGISTRATION = "duplicate_registration"
    CAPACITY_ERROR = "capacity_error"
    UNKNOWN_COURSE = "unknown_course"
    APPLICATION_ERROR = "application_error"
    TRANSACTION_FAILURE = "transaction_failure"
    SYSTEM_FAILURE = "system_failure"

@dataclass(frozen=True)
class MonitoringEvent:
    category: EventCategory
    severity: EventSeverity
    message: str
    source: str = "application"
    context: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = datetime.now()
    event_id: str = f"EVT-{uuid.uuid4().hex[:8].upper()}"

    def as_dict(self):
        return {
            "event_id": self.event_id,
            "timestamp": self.timestamp.isoformat(timespec="seconds"),
            "severity": self.severity.value,
            "category": self.category.value,
            "source": self.source,
            "message": self.message,
            "context": dict(self.context)

        }

    def format_line(self):
        time = self.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        ctx = ""
        if self.context:
            ctx = " | " + ", ".join(f"{k}={v}" for k, v in self.context.items())
        return (
            f"[{time}] {self.severity.value:8} {self.category.value:22} "
            f"{self.source:18} {self.message}{ctx}"
        )