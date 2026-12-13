from datetime import datetime
from math import isfinite

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return value.strip()

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password_bytes(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        return value


class EventRequest(BaseModel):
    event_code: str = Field(min_length=2, max_length=24)
    name: str = Field(min_length=2, max_length=120)
    venue: str = Field(min_length=2, max_length=180)
    category: str = Field(min_length=2, max_length=40)
    event_date: datetime
    ticket_price: float = Field(ge=0)
    seats_available: int = Field(ge=0)
    description: str = Field(default="", max_length=1000)

    @field_validator("ticket_price")
    @classmethod
    def validate_ticket_price(cls, value: float) -> float:
        if not isfinite(value):
            raise ValueError("Ticket price must be a finite number")
        return value

    @field_validator("event_code", "name", "venue", "category", mode="before")
    @classmethod
    def clean_required_text(cls, value: str) -> str:
        if isinstance(value, str):
            return value.strip()
        return value


class EventUpdateRequest(BaseModel):
    event_code: str | None = Field(default=None, min_length=2, max_length=24)
    name: str | None = Field(default=None, min_length=2, max_length=120)
    venue: str | None = Field(default=None, min_length=2, max_length=180)
    category: str | None = Field(default=None, min_length=2, max_length=40)
    event_date: datetime | None = None
    ticket_price: float | None = Field(default=None, ge=0)
    seats_available: int | None = Field(default=None, ge=0)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("ticket_price")
    @classmethod
    def validate_optional_ticket_price(cls, value: float | None) -> float | None:
        if value is not None and not isfinite(value):
            raise ValueError("Ticket price must be a finite number")
        return value

    @field_validator("event_code", "name", "venue", "category", mode="before")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if isinstance(value, str):
            return value.strip()
        return value


class BookingRequest(BaseModel):
    tickets: int = Field(ge=1)
    event_id: str | None = None


class AddSeatsRequest(BaseModel):
    seats: int = Field(ge=1)
