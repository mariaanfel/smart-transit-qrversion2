from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models.models import Booking, Route, Ticket
from ..models.schemas import BookingCreate, BookingOut
from ..qr_generator import new_booking_ref, new_ticket_id

router = APIRouter(tags=["bookings"])


@router.post("/bookings", response_model=BookingOut, status_code=201)
def create_booking(payload: BookingCreate, db: Session = Depends(get_db)):
    """Create a booking (payment is simulated) and one unique ticket per passenger seat."""
    route = db.get(Route, payload.route_id)
    if route is None:
        raise HTTPException(status_code=404, detail="Route not found")
    if payload.travel_date < date.today():
        raise HTTPException(status_code=400, detail="Travel date cannot be in the past")

    booking = Booking(
        booking_ref=new_booking_ref(),
        passenger_name=payload.passenger_name,
        email=payload.email,
        route_id=route.id,
        travel_date=payload.travel_date,
        quantity=payload.quantity,
        status="CONFIRMED",
    )
    booking.tickets = [Ticket(ticket_id=new_ticket_id(), status="VALID") for _ in range(payload.quantity)]
    db.add(booking)
    db.commit()                      # UNIQUE constraints guarantee that references and ticket IDs never repeat
    db.refresh(booking)
    return booking


@router.get("/bookings", response_model=list[BookingOut])
def list_bookings(limit: int = 200, db: Session = Depends(get_db)):
    """All bookings, newest first (used by the admin page)."""
    stmt = (select(Booking).options(selectinload(Booking.tickets), selectinload(Booking.route))
            .order_by(Booking.id.desc()).limit(min(max(limit, 1), 1000)))
    return db.scalars(stmt).all()


@router.get("/bookings/{booking_ref}", response_model=BookingOut)
def get_booking(booking_ref: str, db: Session = Depends(get_db)):
    stmt = (select(Booking).options(selectinload(Booking.tickets), selectinload(Booking.route))
            .where(Booking.booking_ref == booking_ref.strip().upper()))
    booking = db.scalars(stmt).first()
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return booking
