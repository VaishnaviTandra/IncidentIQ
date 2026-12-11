"""FastAPI application entry point for IncidentIQ."""

from fastapi import FastAPI, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_engine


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
