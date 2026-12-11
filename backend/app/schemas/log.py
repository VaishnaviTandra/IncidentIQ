"""Log query, upload, and response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field

from app.enums import LogSeverity
from app.schemas.base import ORMModel


class LogResponse(ORMModel):
    id: int
    incident_id: int
    service_id: int | None
    timestamp: datetime
    severity: LogSeverity
    message: str
    source_file: str | None = None


class LogFilter(BaseModel):
    """Query parameters for exploring logs on an incident."""

    incident_id: int | None = None
    service_id: int | None = None
    severity: LogSeverity | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    search: str | None = Field(default=None, max_length=500)
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class LogUploadResponse(BaseModel):
    incident_id: int
    filename: str
    parsed_count: int = Field(ge=0)
    stored_count: int = Field(ge=0)
    skipped_count: int = Field(ge=0)
    services_detected: list[str]
