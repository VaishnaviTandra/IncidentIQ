"""Incident timeline response schema."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.enums import IncidentSeverity, LogSeverity


TimelineItemType = Literal[
    "incident_created",
    "log",
    "event",
    "investigation_note",
]
TimelineSeverity = IncidentSeverity | LogSeverity


class TimelineItem(BaseModel):
    id: int
    type: TimelineItemType
    description: str
    timestamp: datetime
    severity: TimelineSeverity | None = None
    service_id: int | None = None
    user_id: int | None = None
