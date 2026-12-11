"""Association tables that carry no columns of their own."""

from sqlalchemy import Column, ForeignKey, Table

from app.database import Base

incident_services = Table(
    "incident_services",
    Base.metadata,
    Column(
        "incident_id",
        ForeignKey("incidents.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "service_id",
        ForeignKey("services.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)
