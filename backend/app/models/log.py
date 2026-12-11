"""Parsed application log lines attached to an incident."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.enums import LogSeverity, enum_column


class LogEntry(Base):
    __tablename__ = "logs"
    __table_args__ = (
        Index("ix_logs_incident_timestamp", "incident_id", "timestamp"),
        Index("ix_logs_service_severity", "service_id", "severity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    incident_id: Mapped[int] = mapped_column(
        ForeignKey("incidents.id", ondelete="CASCADE"), index=True, nullable=False
    )
    service_id: Mapped[int | None] = mapped_column(
        ForeignKey("services.id", ondelete="SET NULL"), index=True
    )
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    severity: Mapped[LogSeverity] = mapped_column(enum_column(LogSeverity), index=True, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source_file: Mapped[str | None] = mapped_column(String(255))

    incident: Mapped["Incident"] = relationship(back_populates="logs")
    service: Mapped["Service | None"] = relationship(back_populates="logs")


from app.models.incident import Incident  # noqa: E402
from app.models.service import Service  # noqa: E402
