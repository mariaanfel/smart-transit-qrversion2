from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models.models import Booking, Route, Ticket
from ..models.schemas import TicketAdminOut
from ..qr_generator import make_qr_png

router = APIRouter(tags=["tickets"])


@router.get("/tickets", response_model=list[TicketAdminOut])
def list_tickets(limit: int = 500, db: Session = Depends(get_db)):
    """All tickets with passenger, journey and status (used by the admin page)."""
    stmt = (select(Ticket, Booking, Route)
            .join(Booking, Ticket.booking_id == Booking.id)
            .join(Route, Booking.route_id == Route.id)
            .order_by(Ticket.id.desc()).limit(min(max(limit, 1), 2000)))
    return [
        TicketAdminOut(ticket_id=t.ticket_id, booking_ref=b.booking_ref, passenger_name=b.passenger_name,
                       route=f"{r.origin} -> {r.destination}", travel_date=b.travel_date,
                       status=t.status, used_at=t.used_at)
        for t, b, r in db.execute(stmt).all()
    ]


@router.get("/tickets/{ticket_id}/qr")
def ticket_qr(ticket_id: str, db: Session = Depends(get_db)):
    """QR code (PNG) of a ticket. The QR contains only the ticket identifier."""
    ticket_id = ticket_id.strip().upper()
    if db.scalars(select(Ticket.id).where(Ticket.ticket_id == ticket_id)).first() is None:
        raise HTTPException(status_code=404, detail="Ticket not found")
    return Response(content=make_qr_png(ticket_id), media_type="image/png")
