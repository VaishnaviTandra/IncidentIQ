"""FastAPI application entry point for IncidentIQ."""

import hashlib
import secrets
from datetime import datetime

from fastapi import Body, Depends, FastAPI, HTTPException, status
from pydantic import EmailStr
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db, get_engine
from app.enums import EventType, LogSeverity
from app.models.event import Event
from app.models.incident import Incident
from app.models.investigation import InvestigationNote
from app.models.log import LogEntry
from app.models.service import Service, ServiceDependency
from app.models.user import User
from app.schemas.event import EventCreate, EventResponse
from app.schemas.incident import IncidentCreate, IncidentResponse, IncidentUpdate
from app.schemas.investigation import (
    InvestigationNoteCreate,
    InvestigationNoteResponse,
    InvestigationNoteUpdate,
)
from app.schemas.log import LogFilter, LogResponse
from app.schemas.service import (
    ServiceCreate,
    ServiceDependencyCreate,
    ServiceDependencyResponse,
    ServiceResponse,
    ServiceUpdate,
)
from app.schemas.timeline import TimelineItem
from app.schemas.user import UserCreate, UserResponse


app = FastAPI(
    title="IncidentIQ API",
    description="AI-powered Software Incident Investigation Platform",
    version="1.0.0",
)


def _hash_password(password: str) -> str:
    """Return a salted PBKDF2-SHA256 password hash."""
    iterations = 600_000
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt,
        iterations,
    )
    return (
        f"pbkdf2_sha256${iterations}"
        f"${salt.hex()}${password_hash.hex()}"
    )


@app.get("/")
def root() -> dict[str, str]:
    """Return a welcome message and the API running status."""
    return {
        "message": "Welcome to the IncidentIQ API",
        "status": "running",
    }


@app.get("/health")
def health() -> dict[str, str]:
    """Return the API health status."""
    return {"status": "healthy"}


@app.get("/health/db")
def database_health() -> dict[str, str]:
    """Return the database connection status."""
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        ) from error

    return {"status": "healthy", "database": "connected"}


@app.post(
    "/incidents",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_incident(
    incident_data: IncidentCreate,
    db: Session = Depends(get_db),
) -> Incident:
    """Create and persist an incident."""
    incident = Incident(**incident_data.model_dump())

    try:
        db.add(incident)
        db.commit()
        db.refresh(incident)
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create incident",
        ) from error

    return incident


@app.get("/incidents", response_model=list[IncidentResponse])
def list_incidents(db: Session = Depends(get_db)) -> list[Incident]:
    """Return incidents ordered by creation time, newest first."""
    try:
        return (
            db.query(Incident)
            .order_by(Incident.created_at.desc())
            .all()
        )
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve incidents",
        ) from error


@app.get("/incidents/{incident_id}", response_model=IncidentResponse)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
) -> Incident:
    """Return an incident by its ID."""
    try:
        incident = db.get(Incident, incident_id)
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve incident",
        ) from error

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    return incident


@app.put("/incidents/{incident_id}", response_model=IncidentResponse)
def update_incident(
    incident_id: int,
    incident_data: IncidentUpdate,
    db: Session = Depends(get_db),
) -> Incident:
    """Update an incident by its ID."""
    try:
        incident = db.get(Incident, incident_id)
        if incident is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Incident not found",
            )

        for field, value in incident_data.model_dump(exclude_unset=True).items():
            setattr(incident, field, value)

        db.commit()
        db.refresh(incident)
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not update incident",
        ) from error

    return incident


@app.delete(
    "/incidents/{incident_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_incident(
    incident_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Delete an incident by its ID."""
    try:
        incident = db.get(Incident, incident_id)
        if incident is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Incident not found",
            )

        db.delete(incident)
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete incident",
        ) from error


@app.post(
    "/services",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_service(
    service_data: ServiceCreate,
    db: Session = Depends(get_db),
) -> Service:
    """Create and persist a service."""
    service = Service(**service_data.model_dump())

    try:
        db.add(service)
        db.commit()
        db.refresh(service)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A service with this name already exists",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create service",
        ) from error

    return service


@app.get("/services", response_model=list[ServiceResponse])
def list_services(db: Session = Depends(get_db)) -> list[Service]:
    """Return services ordered by creation time, newest first."""
    try:
        return (
            db.query(Service)
            .order_by(Service.created_at.desc())
            .all()
        )
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve services",
        ) from error


@app.get("/services/{service_id}", response_model=ServiceResponse)
def get_service(
    service_id: int,
    db: Session = Depends(get_db),
) -> Service:
    """Return a service by its ID."""
    try:
        service = db.get(Service, service_id)
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve service",
        ) from error

    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found",
        )

    return service


@app.put("/services/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    service_data: ServiceUpdate,
    db: Session = Depends(get_db),
) -> Service:
    """Update a service by its ID."""
    try:
        service = db.get(Service, service_id)
        if service is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Service not found",
            )

        for field, value in service_data.model_dump(exclude_unset=True).items():
            setattr(service, field, value)

        db.commit()
        db.refresh(service)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A service with this name already exists",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not update service",
        ) from error

    return service


@app.delete(
    "/services/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_service(
    service_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Delete a service by its ID."""
    try:
        service = db.get(Service, service_id)
        if service is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Service not found",
            )

        db.delete(service)
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete service",
        ) from error


@app.post(
    "/service-dependencies",
    response_model=ServiceDependencyResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_service_dependency(
    dependency_data: ServiceDependencyCreate,
    db: Session = Depends(get_db),
) -> ServiceDependency:
    """Create a dependency between two existing services."""
    try:
        source_service = db.get(Service, dependency_data.source_service_id)
        target_service = db.get(Service, dependency_data.target_service_id)
        if source_service is None or target_service is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source or target service not found",
            )

        existing_dependency = (
            db.query(ServiceDependency)
            .filter(
                ServiceDependency.source_service_id
                == dependency_data.source_service_id,
                ServiceDependency.target_service_id
                == dependency_data.target_service_id,
            )
            .first()
        )
        if existing_dependency is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Service dependency already exists",
            )

        dependency = ServiceDependency(**dependency_data.model_dump())
        db.add(dependency)
        db.commit()
        db.refresh(dependency)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Service dependency already exists",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create service dependency",
        ) from error

    return dependency


@app.get(
    "/service-dependencies",
    response_model=list[ServiceDependencyResponse],
)
def list_service_dependencies(
    source_service_id: int | None = None,
    target_service_id: int | None = None,
    db: Session = Depends(get_db),
) -> list[ServiceDependency]:
    """Return service dependencies, optionally filtered by service IDs."""
    try:
        query = db.query(ServiceDependency)
        if source_service_id is not None:
            query = query.filter(
                ServiceDependency.source_service_id == source_service_id
            )
        if target_service_id is not None:
            query = query.filter(
                ServiceDependency.target_service_id == target_service_id
            )
        return query.all()
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve service dependencies",
        ) from error


@app.get(
    "/service-dependencies/{source_service_id}/{target_service_id}",
    response_model=ServiceDependencyResponse,
)
def get_service_dependency(
    source_service_id: int,
    target_service_id: int,
    db: Session = Depends(get_db),
) -> ServiceDependency:
    """Return a dependency identified by its source and target services."""
    try:
        dependency = (
            db.query(ServiceDependency)
            .filter(
                ServiceDependency.source_service_id == source_service_id,
                ServiceDependency.target_service_id == target_service_id,
            )
            .first()
        )
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve service dependency",
        ) from error

    if dependency is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service dependency not found",
        )

    return dependency


@app.delete(
    "/service-dependencies/{source_service_id}/{target_service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_service_dependency(
    source_service_id: int,
    target_service_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Delete a dependency identified by its source and target services."""
    try:
        dependency = (
            db.query(ServiceDependency)
            .filter(
                ServiceDependency.source_service_id == source_service_id,
                ServiceDependency.target_service_id == target_service_id,
            )
            .first()
        )
        if dependency is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Service dependency not found",
            )

        db.delete(dependency)
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete service dependency",
        ) from error


@app.get(
    "/incidents/{incident_id}/timeline",
    response_model=list[TimelineItem],
)
def get_incident_timeline(
    incident_id: int,
    db: Session = Depends(get_db),
) -> list[TimelineItem]:
    """Return an incident's activity in chronological order."""
    try:
        incident = db.get(Incident, incident_id)
        if incident is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Incident not found",
            )

        logs = (
            db.query(LogEntry)
            .filter(LogEntry.incident_id == incident_id)
            .all()
        )
        events = (
            db.query(Event)
            .filter(Event.incident_id == incident_id)
            .all()
        )
        notes = (
            db.query(InvestigationNote)
            .filter(InvestigationNote.incident_id == incident_id)
            .all()
        )
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve incident timeline",
        ) from error

    timeline = [
        TimelineItem(
            id=incident.id,
            type="incident_created",
            description=incident.title,
            timestamp=incident.created_at,
            severity=incident.severity,
        )
    ]
    timeline.extend(
        TimelineItem(
            id=log.id,
            type="log",
            description=log.message,
            timestamp=log.timestamp,
            severity=log.severity,
            service_id=log.service_id,
        )
        for log in logs
    )
    timeline.extend(
        TimelineItem(
            id=event.id,
            type="event",
            description=event.description,
            timestamp=event.timestamp,
        )
        for event in events
    )
    timeline.extend(
        TimelineItem(
            id=note.id,
            type="investigation_note",
            description=note.content,
            timestamp=note.created_at,
            user_id=note.user_id,
        )
        for note in notes
    )

    return sorted(timeline, key=lambda item: item.timestamp)


@app.post(
    "/logs",
    response_model=LogResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_log(
    incident_id: int = Body(...),
    service_id: int | None = Body(default=None),
    timestamp: datetime = Body(...),
    severity: LogSeverity = Body(...),
    message: str = Body(..., min_length=1),
    source_file: str | None = Body(default=None),
    db: Session = Depends(get_db),
) -> LogEntry:
    """Create and persist a log entry."""
    log = LogEntry(
        incident_id=incident_id,
        service_id=service_id,
        timestamp=timestamp,
        severity=severity,
        message=message,
        source_file=source_file,
    )

    try:
        db.add(log)
        db.commit()
        db.refresh(log)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Incident or service does not exist",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create log",
        ) from error

    return log


@app.get("/logs", response_model=list[LogResponse])
def list_logs(
    filters: LogFilter = Depends(),
    db: Session = Depends(get_db),
) -> list[LogEntry]:
    """Return filtered logs ordered by timestamp, newest first."""
    try:
        query = db.query(LogEntry)

        if filters.incident_id is not None:
            query = query.filter(LogEntry.incident_id == filters.incident_id)
        if filters.service_id is not None:
            query = query.filter(LogEntry.service_id == filters.service_id)
        if filters.severity is not None:
            query = query.filter(LogEntry.severity == filters.severity)
        if filters.start_time is not None:
            query = query.filter(LogEntry.timestamp >= filters.start_time)
        if filters.end_time is not None:
            query = query.filter(LogEntry.timestamp <= filters.end_time)
        if filters.search is not None:
            query = query.filter(LogEntry.message.ilike(f"%{filters.search}%"))

        return (
            query.order_by(LogEntry.timestamp.desc())
            .offset(filters.offset)
            .limit(filters.limit)
            .all()
        )
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve logs",
        ) from error


@app.get("/logs/{log_id}", response_model=LogResponse)
def get_log(
    log_id: int,
    db: Session = Depends(get_db),
) -> LogEntry:
    """Return a log entry by its ID."""
    try:
        log = db.get(LogEntry, log_id)
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve log",
        ) from error

    if log is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Log not found",
        )

    return log


@app.put("/logs/{log_id}", response_model=LogResponse)
def update_log(
    log_id: int,
    service_id: int | None = Body(default=None),
    timestamp: datetime | None = Body(default=None),
    severity: LogSeverity | None = Body(default=None),
    message: str | None = Body(default=None, min_length=1),
    source_file: str | None = Body(default=None),
    db: Session = Depends(get_db),
) -> LogEntry:
    """Update a log entry by its ID."""
    try:
        log = db.get(LogEntry, log_id)
        if log is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Log not found",
            )

        updates = {
            "service_id": service_id,
            "timestamp": timestamp,
            "severity": severity,
            "message": message,
            "source_file": source_file,
        }
        for field, value in updates.items():
            if value is not None:
                setattr(log, field, value)

        db.commit()
        db.refresh(log)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Service does not exist",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not update log",
        ) from error

    return log


@app.delete(
    "/logs/{log_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_log(
    log_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Delete a log entry by its ID."""
    try:
        log = db.get(LogEntry, log_id)
        if log is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Log not found",
            )

        db.delete(log)
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete log",
        ) from error


@app.post(
    "/events",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    event_data: EventCreate,
    db: Session = Depends(get_db),
) -> Event:
    """Create and persist an incident event."""
    event = Event(**event_data.model_dump())

    try:
        db.add(event)
        db.commit()
        db.refresh(event)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Incident does not exist",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create event",
        ) from error

    return event


@app.get("/events", response_model=list[EventResponse])
def list_events(db: Session = Depends(get_db)) -> list[Event]:
    """Return events ordered by timestamp, newest first."""
    try:
        return (
            db.query(Event)
            .order_by(Event.timestamp.desc())
            .all()
        )
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve events",
        ) from error


@app.get("/events/{event_id}", response_model=EventResponse)
def get_event(
    event_id: int,
    db: Session = Depends(get_db),
) -> Event:
    """Return an event by its ID."""
    try:
        event = db.get(Event, event_id)
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve event",
        ) from error

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    return event


@app.put("/events/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    incident_id: int | None = Body(default=None),
    event_type: EventType | None = Body(default=None),
    description: str | None = Body(default=None, min_length=1),
    timestamp: datetime | None = Body(default=None),
    db: Session = Depends(get_db),
) -> Event:
    """Update an event by its ID."""
    try:
        event = db.get(Event, event_id)
        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found",
            )

        updates = {
            "incident_id": incident_id,
            "event_type": event_type,
            "description": description,
            "timestamp": timestamp,
        }
        for field, value in updates.items():
            if value is not None:
                setattr(event, field, value)

        db.commit()
        db.refresh(event)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Incident does not exist",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not update event",
        ) from error

    return event


@app.delete(
    "/events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_event(
    event_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Delete an event by its ID."""
    try:
        event = db.get(Event, event_id)
        if event is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Event not found",
            )

        db.delete(event)
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete event",
        ) from error


@app.post(
    "/investigation-notes",
    response_model=InvestigationNoteResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_investigation_note(
    note_data: InvestigationNoteCreate = Body(...),
    db: Session = Depends(get_db),
) -> InvestigationNote:
    """Create and persist an investigation note."""
    note = InvestigationNote(
        incident_id=note_data.incident_id,
        user_id=note_data.user_id,
        content=note_data.content,
    )

    try:
        db.add(note)
        db.commit()
        db.refresh(note)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Incident or user does not exist",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create investigation note",
        ) from error

    return note


@app.get(
    "/investigation-notes",
    response_model=list[InvestigationNoteResponse],
)
def list_investigation_notes(
    db: Session = Depends(get_db),
) -> list[InvestigationNote]:
    """Return investigation notes ordered by creation time, newest first."""
    try:
        return (
            db.query(InvestigationNote)
            .order_by(InvestigationNote.created_at.desc())
            .all()
        )
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve investigation notes",
        ) from error


@app.get(
    "/investigation-notes/{note_id}",
    response_model=InvestigationNoteResponse,
)
def get_investigation_note(
    note_id: int,
    db: Session = Depends(get_db),
) -> InvestigationNote:
    """Return an investigation note by its ID."""
    try:
        note = db.get(InvestigationNote, note_id)
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve investigation note",
        ) from error

    if note is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation note not found",
        )

    return note


@app.put(
    "/investigation-notes/{note_id}",
    response_model=InvestigationNoteResponse,
)
def update_investigation_note(
    note_id: int,
    note_data: InvestigationNoteUpdate,
    db: Session = Depends(get_db),
) -> InvestigationNote:
    """Update an investigation note by its ID."""
    try:
        note = db.get(InvestigationNote, note_id)
        if note is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigation note not found",
            )

        note.content = note_data.content
        db.commit()
        db.refresh(note)
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not update investigation note",
        ) from error

    return note


@app.delete(
    "/investigation-notes/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_investigation_note(
    note_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Delete an investigation note by its ID."""
    try:
        note = db.get(InvestigationNote, note_id)
        if note is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Investigation note not found",
            )

        db.delete(note)
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete investigation note",
        ) from error


@app.post(
    "/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    user_data: UserCreate,
    db: Session = Depends(get_db),
) -> User:
    """Create and persist a user."""
    user = User(
        name=user_data.name,
        email=str(user_data.email),
        password_hash=_hash_password(user_data.password),
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create user",
        ) from error

    return user


@app.get("/users", response_model=list[UserResponse])
def list_users(db: Session = Depends(get_db)) -> list[User]:
    """Return users ordered by creation time, newest first."""
    try:
        return (
            db.query(User)
            .order_by(User.created_at.desc())
            .all()
        )
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve users",
        ) from error


@app.get("/users/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
) -> User:
    """Return a user by its ID."""
    try:
        user = db.get(User, user_id)
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not retrieve user",
        ) from error

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return user


@app.put("/users/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    name: str | None = Body(default=None, min_length=1, max_length=255),
    email: EmailStr | None = Body(default=None),
    password: str | None = Body(default=None, min_length=8, max_length=128),
    db: Session = Depends(get_db),
) -> User:
    """Update a user by its ID."""
    try:
        user = db.get(User, user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        if name is not None:
            user.name = name
        if email is not None:
            user.email = str(email)
        if password is not None:
            user.password_hash = _hash_password(password)

        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this email already exists",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not update user",
        ) from error

    return user


@app.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
) -> None:
    """Delete a user by its ID."""
    try:
        user = db.get(User, user_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        db.delete(user)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User has investigation notes and cannot be deleted",
        ) from error
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not delete user",
        ) from error
