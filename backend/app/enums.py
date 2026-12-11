"""Shared enumerations used by database models and API schemas."""

from enum import Enum

from sqlalchemy import Enum as SqlEnum


def enum_column(enum_cls: type[Enum], length: int = 32) -> SqlEnum:
    """Store enum values ('high') rather than member names ('HIGH')."""
    return SqlEnum(
        enum_cls,
        native_enum=False,
        length=length,
        values_callable=lambda choices: [item.value for item in choices],
    )


class ServiceStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    DOWN = "down"
    UNKNOWN = "unknown"


class IncidentSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, Enum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    CLOSED = "closed"


class LogSeverity(str, Enum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class EventType(str, Enum):
    INCIDENT_CREATED = "incident_created"
    STATUS_CHANGED = "status_changed"
    LOG_UPLOADED = "log_uploaded"
    NOTE_ADDED = "note_added"
    SERVICE_LINKED = "service_linked"
    INVESTIGATION_STARTED = "investigation_started"
    INVESTIGATION_COMPLETED = "investigation_completed"
