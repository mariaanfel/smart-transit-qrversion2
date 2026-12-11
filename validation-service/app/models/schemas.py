from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class ValidateRequest(BaseModel):
    ticket_id: str = Field(min_length=1, max_length=40)


class ValidateResponse(BaseModel):
    ticket_id: str
    result: str                       # VALID | INVALID
    reason: str                       # OK | NOT_FOUND | ALREADY_USED | EXPIRED | BOOKING_INVALID | ...
    validated_at: datetime
    passenger_name: str | None = None
    travel_date: date | None = None


class ValidationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    ticket_id: str
    result: str
    reason: str
    validated_at: datetime


class StatsOut(BaseModel):
    total: int
    valid: int
    invalid: int
    by_reason: dict[str, int]
