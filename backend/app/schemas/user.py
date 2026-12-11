"""User request and response schemas. Password hashes never leave the API."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.schemas.base import ORMModel


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserResponse(ORMModel):
    id: int
    name: str
    email: EmailStr
    created_at: datetime
