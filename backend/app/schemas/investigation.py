"""Investigation request, live result, stored report, and note schemas.

InvestigationResponse is the result of a Gemini run, grounded in log evidence.
InvestigationReportResponse is that result after it has been stored.
"""

from datetime import datetime

from pydantic import BaseModel, Field

from app.enums import LogSeverity
from app.schemas.base import ORMModel


class EvidenceItem(BaseModel):
    log_id: int
    service_name: str | None = None
    timestamp: datetime
    severity: LogSeverity
    message: str


class InvestigationRequest(BaseModel):
    incident_id: int
    additional_context: str | None = Field(
        default=None,
        max_length=4000,
        description="Optional developer context. The investigation still has to cite log evidence.",
    )


class InvestigationResponse(BaseModel):
    incident_id: int
    summary: str
    root_causes: list[str] = Field(min_length=1)
    correlated_services: list[str]
    recommendations: list[str] = Field(min_length=1)
    confidence: float = Field(ge=0, le=1)
    evidence: list[EvidenceItem]


class InvestigationReportResponse(ORMModel):
    id: int
    incident_id: int
    summary: str
    root_causes: list[str]
    recommendations: list[str]
    confidence: float = Field(ge=0, le=1)
    created_at: datetime


class InvestigationNoteCreate(BaseModel):
    incident_id: int
    user_id: int
    content: str = Field(min_length=1, max_length=10000)


class InvestigationNoteUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=10000)


class InvestigationNoteResponse(ORMModel):
    id: int
    incident_id: int
    user_id: int
    content: str
    created_at: datetime
