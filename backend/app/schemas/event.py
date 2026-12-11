"""Incident timeline schemas."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.enums import EventType
from app.schemas.base import ORMModel


class EventCreate(BaseModel):
    incident_id: int
    event_type: EventType
    description: str = Field(min_length=1)
    timestamp: datetime


class EventResponse(ORMModel):
    id: int
    incident_id: int
    event_type: EventType
    description: str
    timestamp: datetime
