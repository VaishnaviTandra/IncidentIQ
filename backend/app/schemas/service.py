"""Service and service-dependency request and response schemas."""

from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.enums import ServiceStatus
from app.schemas.base import ORMModel


class ServiceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    status: ServiceStatus = ServiceStatus.UNKNOWN


class ServiceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = None
    status: ServiceStatus | None = None


class ServiceResponse(ORMModel):
    id: int
    name: str
    description: str | None
    status: ServiceStatus
    created_at: datetime
    updated_at: datetime


class ServiceDependencyCreate(BaseModel):
    """source_service_id depends on target_service_id."""

    source_service_id: int
    target_service_id: int

    @model_validator(mode="after")
    def reject_self_dependency(self):
        if self.source_service_id == self.target_service_id:
            raise ValueError("A service cannot depend on itself")
        return self


class ServiceDependencyResponse(ORMModel):
    id: int
    source_service_id: int
    target_service_id: int
