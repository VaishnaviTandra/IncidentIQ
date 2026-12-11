"""Registered application services and the dependencies between them.

A row in service_dependencies means the source service depends on the target
service: a failure in the target can cascade into the source.
"""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.enums import ServiceStatus, enum_column
from app.models.associations import incident_services


class Service(Base):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ServiceStatus] = mapped_column(
        enum_column(ServiceStatus), nullable=False, default=ServiceStatus.UNKNOWN
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    dependencies: Mapped[list["ServiceDependency"]] = relationship(
        back_populates="source_service",
        foreign_keys="ServiceDependency.source_service_id",
        cascade="all, delete-orphan",
    )
    dependents: Mapped[list["ServiceDependency"]] = relationship(
        back_populates="target_service",
        foreign_keys="ServiceDependency.target_service_id",
        cascade="all, delete-orphan",
    )
    incidents: Mapped[list["Incident"]] = relationship(
        secondary=incident_services, back_populates="services"
    )
    logs: Mapped[list["LogEntry"]] = relationship(back_populates="service")


class ServiceDependency(Base):
    __tablename__ = "service_dependencies"
    __table_args__ = (
        UniqueConstraint(
            "source_service_id",
            "target_service_id",
            name="uq_service_dependency",
        ),
        CheckConstraint(
            "source_service_id <> target_service_id",
            name="ck_service_dependency_not_self",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source_service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"), index=True, nullable=False
    )
    target_service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="CASCADE"), index=True, nullable=False
    )

    source_service: Mapped[Service] = relationship(
        back_populates="dependencies", foreign_keys=[source_service_id]
    )
    target_service: Mapped[Service] = relationship(
        back_populates="dependents", foreign_keys=[target_service_id]
    )


from app.models.incident import Incident  # noqa: E402
from app.models.log import LogEntry  # noqa: E402
