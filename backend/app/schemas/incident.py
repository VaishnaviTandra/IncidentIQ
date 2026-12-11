"""Incident request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.enums import IncidentSeverity, IncidentStatus
from app.schemas.base import ORMModel
from app.schemas.service import ServiceResponse


class IncidentCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    severity: IncidentSeverity
    status: IncidentStatus = IncidentStatus.OPEN
    service_ids: list[int] = Field(default_factory=list)


class IncidentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    severity: IncidentSeverity | None = None
    status: IncidentStatus | None = None
    service_ids: list[int] | None = None


class IncidentResponse(ORMModel):
    id: int
    title: str
    description: str | None
    severity: IncidentSeverity
    status: IncidentStatus
    created_at: datetime
    updated_at: datetime
    services: list[ServiceResponse] = Field(default_factory=list)
