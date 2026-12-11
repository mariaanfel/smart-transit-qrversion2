"""Pydantic schemas (request and response bodies)."""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class RouteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    origin: str
    destination: str
    price: int


class BookingCreate(BaseModel):
    passenger_name: str = Field(min_length=2, max_length=120)
    email: str | None = Field(default=None, max_length=160)
    route_id: int
    travel_date: date
    quantity: int = Field(ge=1, le=10)

    @field_validator("passenger_name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 2:
            raise ValueError("passenger_name is too short")
        return v

    @field_validator("email")
    @classmethod
    def check_email(cls, v):
        if v is None or v.strip() == "":
            return None                      # email is optional
        v = v.strip()
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("email is not valid")
        return v


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    ticket_id: str
    status: str
    used_at: datetime | None = None


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    booking_ref: str
    passenger_name: str
    email: str | None
    route: RouteOut
    travel_date: date
    quantity: int
    status: str
    created_at: datetime
    tickets: list[TicketOut]


class TicketAdminOut(BaseModel):
    ticket_id: str
    booking_ref: str
    passenger_name: str
    route: str
    travel_date: date
    status: str
    used_at: datetime | None
