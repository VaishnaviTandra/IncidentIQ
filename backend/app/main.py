"""FastAPI application entry point for IncidentIQ."""

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db, get_engine
from app.models.incident import Incident
from app.schemas.incident import IncidentCreate, IncidentResponse, IncidentUpdate


app = FastAPI(
    title="IncidentIQ API",
    description="AI-powered Software Incident Investigation Platform",
    version="1.0.0",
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
