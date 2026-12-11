"""Ticket validation logic.

Checks (in order):
  1. the ticket exists
  2. its booking is valid (CONFIRMED)
  3. the ticket is still valid for the journey (travel date not in the past)
  4. the ticket has not been used yet  -> consumed with ONE atomic UPDATE

Step 4 is the key point: "UPDATE tickets SET status='USED' WHERE id=? AND status='VALID'" is executed by the
database as a single atomic statement. If two controllers scan the same ticket at the same moment, PostgreSQL makes
the second UPDATE wait for the first one, then re-evaluates the WHERE clause: it matches 0 rows, so the second scan
is rejected as ALREADY_USED. Reading the status first and writing later would NOT be safe (race condition).
"""
import os
from datetime import date, datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from .models.models import Booking, Ticket, Validation

VALID, INVALID = "VALID", "INVALID"


def _strict_date() -> bool:
    # STRICT_TRAVEL_DATE=true  -> a ticket is only valid ON its travel date.
    # default (false)          -> a ticket is valid from the booking until its travel date (inclusive).
    return os.getenv("STRICT_TRAVEL_DATE", "false").lower() == "true"


def validate_ticket(db: Session, raw_ticket_id: str) -> dict:
    ticket_id = (raw_ticket_id or "").strip().upper()
    now = datetime.now(timezone.utc)
    today = date.today()

    row = db.execute(
        select(Ticket, Booking).join(Booking, Ticket.booking_id == Booking.id).where(Ticket.ticket_id == ticket_id)
    ).first()

    if row is None:
        result, reason = INVALID, "NOT_FOUND"
    else:
        ticket, booking = row
        if booking.status != "CONFIRMED":
            result, reason = INVALID, "BOOKING_INVALID"
        elif ticket.status not in ("VALID", "USED"):
            result, reason = INVALID, "TICKET_INVALID"
        elif booking.travel_date < today:
            result, reason = INVALID, "EXPIRED"
        elif _strict_date() and booking.travel_date > today:
            result, reason = INVALID, "NOT_YET_VALID"
        else:
            # ---- atomic consumption: only one caller can ever get rowcount == 1 ----
            outcome = db.execute(
                update(Ticket)
                .where(Ticket.id == ticket.id, Ticket.status == "VALID")
                .values(status="USED", used_at=now)
            )
            if outcome.rowcount == 1:
                result, reason = VALID, "OK"
            else:
                result, reason = INVALID, "ALREADY_USED"

    db.add(Validation(ticket_id=ticket_id, result=result, reason=reason, validated_at=now))
    db.commit()          # ticket update and validation log are saved together

    info = {"ticket_id": ticket_id, "result": result, "reason": reason, "validated_at": now}
    if row is not None:
        info["passenger_name"] = row[1].passenger_name
        info["travel_date"] = row[1].travel_date
    return info
