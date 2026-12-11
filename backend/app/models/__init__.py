"""ORM models. Importing this package registers every table on Base.metadata.

Tables
------
users                    Accounts.
services                 Registered application services.
service_dependencies     Directed dependency: source depends on target.
incidents                Investigation cases.
incident_services        Services affected by an incident.
logs                     Parsed log lines for an incident.
events                   Chronological incident timeline.
investigation_reports    Stored Gemini investigation results.
investigation_notes      Developer notes on an incident.
"""

from app.models.associations import incident_services
from app.models.event import Event
from app.models.incident import Incident
from app.models.investigation import InvestigationNote, InvestigationReport
from app.models.log import LogEntry
from app.models.service import Service, ServiceDependency
from app.models.user import User

__all__ = [
    "Event",
    "Incident",
    "InvestigationNote",
    "InvestigationReport",
    "LogEntry",
    "Service",
    "ServiceDependency",
    "User",
    "incident_services",
]
