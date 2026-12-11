"""Incident records and the services each incident affects."""

from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.enums import IncidentSeverity, IncidentStatus, enum_column
from app.models.associations import incident_services


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[IncidentSeverity] = mapped_column(
        enum_column(IncidentSeverity), index=True, nullable=False
    )
    status: Mapped[IncidentStatus] = mapped_column(
        enum_column(IncidentStatus), index=True, nullable=False, default=IncidentStatus.OPEN
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    services: Mapped[list["Service"]] = relationship(
        secondary=incident_services, back_populates="incidents"
    )
    logs: Mapped[list["LogEntry"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )
    events: Mapped[list["Event"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )
    reports: Mapped[list["InvestigationReport"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )
    notes: Mapped[list["InvestigationNote"]] = relationship(
        back_populates="incident", cascade="all, delete-orphan"
    )


from app.models.event import Event  # noqa: E402
from app.models.investigation import InvestigationNote, InvestigationReport  # noqa: E402
from app.models.log import LogEntry  # noqa: E402
from app.models.service import Service  # noqa: E402
